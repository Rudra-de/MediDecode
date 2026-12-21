from datetime import datetime, timedelta, timezone
import base64
import hashlib
import hmac
import io
import secrets
import uuid
from bson import ObjectId
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse, PlainTextResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field
from pymongo.errors import DuplicateKeyError
from PIL import Image, ImageDraw, ImageFont
import fitz
from .core.config import settings
from .database import db, ensure_indexes, client, get_files
from .security import current_user, hash_password, verify_password, issue_token, oauth, token_fingerprint
from .services.labs import parse_pdf_text, status_for, DISCLAIMER
from .services.time_utils import is_expired
from .services.ai import explain

app=FastAPI(title="AI Lab Report Explainer", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_url], allow_credentials=True, allow_methods=["GET","POST","PUT","DELETE"], allow_headers=["Authorization","Content-Type"])

def out(doc):
    if not doc: return doc
    doc=dict(doc); doc["id"]=str(doc.pop("_id")); file_id=doc.pop("file_id",None); doc["has_file"]=bool(file_id); doc["user_id"]=str(doc.get("user_id","")); doc["report_id"]=str(doc.get("report_id","")); return doc

@app.on_event("startup")
async def startup():
    if len(settings.jwt_secret_key)<32: raise RuntimeError("JWT_SECRET_KEY must contain at least 32 characters")
    await client.admin.command("ping"); await ensure_indexes()

@app.on_event("shutdown")
async def shutdown(): client.close()

@app.get("/api/health")
async def health():
    try: await client.admin.command("ping"); return {"status":"ok","database":"connected"}
    except Exception: raise HTTPException(503,"Database unavailable")

class Signup(BaseModel):
    name: str=Field(min_length=1,max_length=100)
    email: EmailStr
    password: str=Field(min_length=10,max_length=128)
    captcha_token: str=""
    captcha_id: str=""
class Login(BaseModel): email: EmailStr; password: str; captcha_token: str=""; captcha_id: str=""
class Manual(BaseModel): test_name: str=Field(min_length=1,max_length=120); value: float; unit: str=Field(default="",max_length=40); reference_range: str=Field(default="",max_length=100); notes: str=Field(default="",max_length=1000)
class PasswordChange(BaseModel): current_password: str=Field(min_length=1,max_length=128); new_password: str=Field(min_length=10,max_length=128)

def captcha_digest(answer: str) -> str:
    return hashlib.sha256(answer.strip().encode("ascii",errors="ignore")).hexdigest()

@app.get("/api/auth/captcha")
async def captcha_image():
    answer=f"{secrets.randbelow(90000)+10000}"
    challenge_id=str(uuid.uuid4())
    image=Image.new("RGB",(180,58),(245,248,255)); draw=ImageDraw.Draw(image)
    for _ in range(7):
        x1=secrets.randbelow(180); y1=secrets.randbelow(58); x2=secrets.randbelow(180); y2=secrets.randbelow(58)
        draw.line((x1,y1,x2,y2),fill=(secrets.randbelow(75)+150,secrets.randbelow(75)+150,225),width=1)
    font=ImageFont.load_default(size=31)
    for i,char in enumerate(answer):
        draw.text((13+i*32,9+secrets.randbelow(8)),char,font=font,fill=(35,64,112),stroke_width=0)
    buffer=io.BytesIO(); image.save(buffer,format="PNG")
    await db.captcha_challenges.insert_one({"_id":challenge_id,"answer_hash":captcha_digest(answer),"expires_at":datetime.now(timezone.utc)+timedelta(minutes=5)})
    encoded=base64.b64encode(buffer.getvalue()).decode("ascii")
    return {"captcha_id":challenge_id,"image_data":"data:image/png;base64,"+encoded}

async def captcha(challenge_id: str, answer: str):
    challenge=await db.captcha_challenges.find_one_and_delete({"_id":challenge_id}) if challenge_id else None
    if not challenge or is_expired(challenge.get("expires_at")) or not hmac.compare_digest(challenge.get("answer_hash",""),captcha_digest(answer)):
        raise HTTPException(400,"CAPTCHA is incorrect or expired. Please try the new challenge.")

@app.post("/api/auth/signup",status_code=201)
async def signup(body: Signup):
    await captcha(body.captcha_id,body.captcha_token)
    doc={"name":body.name.strip(),"email":body.email.lower(),"password_hash":hash_password(body.password),"created_at":datetime.now(timezone.utc)}
    try: result=await db.users.insert_one(doc)
    except DuplicateKeyError: raise HTTPException(409,"An account with this email already exists")
    token,exp=issue_token(str(result.inserted_id)); await db.user_sessions.insert_one({"user_id":result.inserted_id,"token_hash":token_fingerprint(token),"expires_at":exp}); return {"access_token":token,"token_type":"bearer","expires_at":exp,"user":{"id":str(result.inserted_id),"name":doc["name"],"email":doc["email"]}}

@app.post("/api/auth/login")
async def login(body: Login):
    await captcha(body.captcha_id,body.captcha_token)
    user=await db.users.find_one({"email":body.email.lower()})
    if not user or not verify_password(body.password,user["password_hash"]): raise HTTPException(401,"Email or password is incorrect")
    token,exp=issue_token(str(user["_id"])); await db.user_sessions.insert_one({"user_id":user["_id"],"token_hash":token_fingerprint(token),"expires_at":exp})
    return {"access_token":token,"token_type":"bearer","expires_at":exp,"user":{"id":str(user["_id"]),"name":user["name"],"email":user["email"]}}

@app.post("/api/auth/logout")
async def logout(token: str=Depends(oauth),user=Depends(current_user)):
    await db.user_sessions.delete_one({"user_id":user["_id"],"token_hash":token_fingerprint(token)})
    return {"message":"Session revoked"}

@app.get("/api/profile")
async def profile(user=Depends(current_user)): return {"id":str(user["_id"]),"name":user["name"],"email":user["email"]}

@app.put("/api/profile")
async def update_profile(body: dict,user=Depends(current_user)):
    name=str(body.get("name","")).strip()
    if not name or len(name)>100: raise HTTPException(422,"Name must be 1 to 100 characters")
    await db.users.update_one({"_id":user["_id"]},{"$set":{"name":name,"updated_at":datetime.now(timezone.utc)}}); return {"id":str(user["_id"]),"name":name,"email":user["email"]}

@app.put("/api/profile/password")
async def change_password(body: PasswordChange,user=Depends(current_user)):
    if not verify_password(body.current_password,user["password_hash"]): raise HTTPException(400,"Current password is incorrect")
    if verify_password(body.new_password,user["password_hash"]): raise HTTPException(422,"New password must differ from the current password")
    await db.users.update_one({"_id":user["_id"]},{"$set":{"password_hash":hash_password(body.new_password),"updated_at":datetime.now(timezone.utc)}})
    await db.user_sessions.delete_many({"user_id":user["_id"]})
    return {"message":"Password updated. Sign in again on your devices."}

@app.delete("/api/account")
async def delete_account(body: dict,user=Depends(current_user)):
    if not verify_password(str(body.get("password","")),user["password_hash"]): raise HTTPException(400,"Password is incorrect")
    uid=user["_id"]
    async for report in db.lab_reports.find({"user_id":uid},{"file_id":1}):
        if report.get("file_id"):
            try: await get_files().delete(report["file_id"])
            except Exception: pass
    for c in [db.lab_reports,db.test_results,db.ai_explanations,db.user_sessions,db.audit_logs]: await c.delete_many({"user_id":uid})
    await db.users.delete_one({"_id":uid}); return {"message":"Account and associated data deleted"}

@app.post("/api/reports/upload",status_code=201)
async def upload_report(file: UploadFile=File(...),user=Depends(current_user)):
    if file.content_type!="application/pdf" and not (file.filename or "").lower().endswith(".pdf"): raise HTTPException(415,"Upload a PDF file")
    data=await file.read(settings.max_upload_mb*1024*1024+1)
    if len(data)>settings.max_upload_mb*1024*1024: raise HTTPException(413,f"PDF exceeds {settings.max_upload_mb} MB")
    if not data.startswith(b"%PDF"): raise HTTPException(415,"File is not a valid PDF")
    try:
        doc=fitz.open(stream=data,filetype="pdf"); text="\n".join(page.get_text() for page in doc); doc.close()
    except Exception: raise HTTPException(422,"Could not read this PDF")
    if not text.strip():
        try:
            import io
            import pytesseract
            from PIL import Image
            doc=fitz.open(stream=data,filetype="pdf")
            pages=[]
            for page in doc:
                pix=page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)
                pages.append(pytesseract.image_to_string(Image.open(io.BytesIO(pix.tobytes("png")))))
            doc.close(); text="\n".join(pages)
        except Exception: text=""
    if not text.strip(): raise HTTPException(422,"No readable text was found. For scanned PDFs, install Tesseract OCR and make it available to the backend.")
    results=parse_pdf_text(text)
    file_id=await get_files().upload_from_stream((file.filename or "lab-report.pdf")[:255],data,metadata={"user_id":str(user["_id"]),"content_type":"application/pdf"})
    rid=(await db.lab_reports.insert_one({"user_id":user["_id"],"name":(file.filename or "Lab report")[:255],"file_id":file_id,"created_at":datetime.now(timezone.utc),"status":"analyzed" if results else "needs_review","text":text[:100000],"test_count":len(results)})).inserted_id
    if results: await db.test_results.insert_many([{**r,"user_id":user["_id"],"report_id":rid,"created_at":datetime.now(timezone.utc)} for r in results])
    return {"id":str(rid),"name":file.filename,"test_results":results,"status":"analyzed" if results else "needs_review","disclaimer":DISCLAIMER}

@app.post("/api/reports/manual",status_code=201)
async def manual(body: Manual,user=Depends(current_user)):
    r=body.model_dump(); r["status"]=status_for(r["value"],r["reference_range"]); r["created_at"]=datetime.now(timezone.utc); r["user_id"]=user["_id"]; r["source"]="manual"
    rid=(await db.lab_reports.insert_one({"user_id":user["_id"],"name":"Manual entry: "+r["test_name"],"created_at":r["created_at"],"status":"analyzed","test_count":1})).inserted_id
    r["report_id"]=rid; await db.test_results.insert_one(r); r.pop("user_id"); r.pop("report_id"); r.pop("created_at"); return {"report_id":str(rid),"test_result":r,"disclaimer":DISCLAIMER}

@app.get("/api/reports")
async def reports(user=Depends(current_user)):
    docs=await db.lab_reports.find({"user_id":user["_id"]},{"text":0}).sort("created_at",-1).to_list(200); return [out(x) for x in docs]

@app.get("/api/reports/{rid}")
async def report_detail(rid: str,user=Depends(current_user)):
    try: oid=ObjectId(rid)
    except Exception: raise HTTPException(404,"Report not found")
    report=await db.lab_reports.find_one({"_id":oid,"user_id":user["_id"]},{"text":0})
    if not report: raise HTTPException(404,"Report not found")
    rows=await db.test_results.find({"report_id":oid,"user_id":user["_id"]}).to_list(500)
    explanations=await db.ai_explanations.find({"report_id":oid,"user_id":user["_id"],"superseded":{"$ne":True}},{"_id":0,"explanations":1,"language":1,"created_at":1}).sort("created_at",-1).to_list(20)
    return {"report":out(report),"test_results":[out(x) for x in rows],"explanations":explanations,"disclaimer":DISCLAIMER}

@app.get("/api/reports/{rid}/comparison")
async def report_comparison(rid: str,user=Depends(current_user)):
    try: oid=ObjectId(rid)
    except Exception: raise HTTPException(404,"Report not found")
    current=await db.lab_reports.find_one({"_id":oid,"user_id":user["_id"]})
    if not current: raise HTTPException(404,"Report not found")
    previous=await db.lab_reports.find({"user_id":user["_id"],"created_at":{"$lt":current["created_at"]}}).sort("created_at",-1).to_list(200)
    previous_by_id={report["_id"]:report for report in previous}
    old_rows=await db.test_results.find({"report_id":{"$in":list(previous_by_id)},"user_id":user["_id"]}).to_list(100000) if previous_by_id else []
    current_rows=await db.test_results.find({"report_id":oid,"user_id":user["_id"]}).to_list(500)
    comparisons=[]
    for row in current_rows:
        match=next((old for old in old_rows if old.get("test_name","").strip().casefold()==row.get("test_name","").strip().casefold() and old.get("unit","").strip().casefold()==row.get("unit","").strip().casefold()),None)
        if match:
            old=match
            report=previous_by_id[old["report_id"]]
            comparisons.append({"test_name":row.get("test_name"),"unit":row.get("unit",""),"current_value":row.get("value"),"previous_value":old.get("value"),"current_status":row.get("status","unknown"),"previous_status":old.get("status","unknown"),"previous_report_name":report.get("name","Previous report"),"previous_report_date":report.get("created_at")})
    return {"comparisons":comparisons}

@app.post("/api/reports/{rid}/reanalyze")
async def reanalyze_report(rid: str,user=Depends(current_user)):
    try: oid=ObjectId(rid)
    except Exception: raise HTTPException(404,"Report not found")
    report=await db.lab_reports.find_one({"_id":oid,"user_id":user["_id"]},{"text":1,"file_id":1})
    if not report: raise HTTPException(404,"Report not found")
    if not report.get("text"): raise HTTPException(422,"This report has no stored extracted text. Upload the PDF again to analyze it.")
    rows=parse_pdf_text(report["text"])
    await db.test_results.delete_many({"report_id":oid,"user_id":user["_id"]})
    if rows:
        await db.test_results.insert_many([{**row,"user_id":user["_id"],"report_id":oid,"created_at":datetime.now(timezone.utc)} for row in rows])
    status="analyzed" if rows else "needs_review"
    await db.lab_reports.update_one({"_id":oid,"user_id":user["_id"]},{"$set":{"test_count":len(rows),"status":status,"updated_at":datetime.now(timezone.utc)}})
    return {"test_results":rows,"test_count":len(rows),"status":status,"message":f"Found {len(rows)} test result(s)." if rows else "No recognizable test rows were found. Try manual entry for this report."}

@app.get("/api/reports/{rid}/file")
async def report_file(rid: str,user=Depends(current_user)):
    try: oid=ObjectId(rid)
    except Exception: raise HTTPException(404,"Report not found")
    report=await db.lab_reports.find_one({"_id":oid,"user_id":user["_id"]})
    if not report or not report.get("file_id"): raise HTTPException(404,"Original PDF is unavailable")
    try: stream=await get_files().open_download_stream(report["file_id"])
    except Exception: raise HTTPException(404,"Original PDF is unavailable")
    async def chunks():
        while chunk:=await stream.readchunk(): yield chunk
    filename="".join(ch for ch in report["name"] if ch.isalnum() or ch in " ._-")[:180] or "lab-report.pdf"
    return StreamingResponse(chunks(),media_type="application/pdf",headers={"Content-Disposition":f'attachment; filename="{filename}"'})

@app.get("/api/reports/{rid}/summary")
async def report_summary(rid: str,user=Depends(current_user)):
    try: oid=ObjectId(rid)
    except Exception: raise HTTPException(404,"Report not found")
    report=await db.lab_reports.find_one({"_id":oid,"user_id":user["_id"]},{"text":0})
    if not report: raise HTTPException(404,"Report not found")
    rows=await db.test_results.find({"report_id":oid,"user_id":user["_id"]}).to_list(500)
    lines=[report["name"],report["created_at"].isoformat(),""]
    lines.extend(f"{r.get('test_name','Test')}: {r.get('value','—')} {r.get('unit','')} | Range: {r.get('reference_range') or 'Not available'} | {r.get('status','not_available')}" for r in rows)
    lines.extend(["",DISCLAIMER])
    return PlainTextResponse("\n".join(lines),headers={"Content-Disposition":f'attachment; filename="lab-report-{rid}-summary.txt"'})

@app.delete("/api/reports/{rid}")
async def delete_report(rid: str,user=Depends(current_user)):
    try: oid=ObjectId(rid)
    except Exception: raise HTTPException(404,"Report not found")
    report=await db.lab_reports.find_one({"_id":oid,"user_id":user["_id"]})
    result=await db.lab_reports.delete_one({"_id":oid,"user_id":user["_id"]})
    if not result.deleted_count: raise HTTPException(404,"Report not found")
    if report.get("file_id"):
        try: await get_files().delete(report["file_id"])
        except Exception: pass
    await db.test_results.delete_many({"report_id":oid,"user_id":user["_id"]}); await db.ai_explanations.delete_many({"report_id":oid,"user_id":user["_id"]}); return {"message":"Report deleted"}

@app.post("/api/explanations")
async def ai_explain(body: dict,user=Depends(current_user)):
    report_id=body.get("report_id")
    if report_id:
        try: oid=ObjectId(report_id)
        except Exception: raise HTTPException(404,"Report not found")
        if not await db.lab_reports.find_one({"_id":oid,"user_id":user["_id"]}): raise HTTPException(404,"Report not found")
        results=await db.test_results.find({"report_id":oid,"user_id":user["_id"]},{"_id":0,"user_id":0,"report_id":0,"created_at":0}).to_list(100)
    else:
        results=body.get("results")
    if not isinstance(results,list) or not results or len(results)>100: raise HTTPException(422,"Provide 1 to 100 results")
    for item in results:
        if not isinstance(item,dict) or not isinstance(item.get("test_name"),str) or len(item["test_name"])>120:
            raise HTTPException(422,"Each result must include a valid test name")
        for field in ("unit","reference_range","status"):
            if field in item and (not isinstance(item[field],str) or len(item[field])>120): raise HTTPException(422,f"Invalid {field}")
    language=body.get("language", "English")
    response=await explain(results, language)
    if report_id:
        await db.ai_explanations.insert_one({"user_id":user["_id"],"report_id":oid,"language":language,"explanations":response["explanations"],"created_at":datetime.now(timezone.utc)})
    return response

