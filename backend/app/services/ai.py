import json
from openai import AsyncOpenAI
from fastapi import HTTPException
from ..core.config import settings
from .labs import DISCLAIMER

async def explain(results):
    if not settings.openai_api_key:
        raise HTTPException(503, "AI explanations are unavailable: configure OPENAI_API_KEY on the backend.")
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    prompt = {"results": results, "task": "For each supplied lab result, return JSON array entries with test_name, what_test_is, result_meaning, why_performed, range_note, general_factors, doctor_questions (array). Use plain English, avoid diagnosis, treatment or medication advice. Do not infer missing ranges or values. Include no claim beyond the supplied result."}
    try:
        res = await client.chat.completions.create(model=settings.openai_model, temperature=0.2, response_format={"type":"json_object"}, messages=[{"role":"system","content":"You are an educational lab-report explainer, not a clinician. Do not diagnose or prescribe. Return an object with an explanations array."},{"role":"user","content":json.dumps(prompt)}])
        data=json.loads(res.choices[0].message.content or "{}")
        if not isinstance(data.get("explanations"), list): raise ValueError("invalid response")
        return {"explanations": data["explanations"], "disclaimer": DISCLAIMER}
    except HTTPException: raise
    except Exception as exc:
        raise HTTPException(502, "The explanation service could not produce a valid response. Please try again.") from exc
