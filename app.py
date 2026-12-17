import os
import streamlit as st
from dotenv import load_dotenv
from hindsight_client import Hindsight
from openai import OpenAI

load_dotenv()

st.set_page_config(page_title="MotorMind AI", page_icon="⚙️")
st.title("⚙️ MotorMind AI")
st.subheader("Hindsight-Powered Motor Fault Diagnosis Assistant")

try:
    HINDSIGHT_API_KEY = st.secrets["HINDSIGHT_API_KEY"]
    GROQ_API_KEY = st.secrets["GROQ_API_KEY"]
except Exception:
    HINDSIGHT_API_KEY = os.getenv("HINDSIGHT_API_KEY")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
BANK_ID = "motormind-eee"

if not HINDSIGHT_API_KEY or not GROQ_API_KEY:
    st.error("API keys are missing. Configure them in your environment.")
    st.stop()

@st.cache_resource
def setup_clients():
    hindsight = Hindsight(
       base_url="https://api.hindsight.vectorize.io",
        api_key=HINDSIGHT_API_KEY
    )
    groq = OpenAI(
        api_key=GROQ_API_KEY,
        base_url="https://api.groq.com/openai/v1"
    )
    try:
        hindsight.create_bank(
            bank_id=BANK_ID,
            name="MotorMind AI Fault History"
        )
    except Exception:
        pass
    return hindsight, groq

try:
    hindsight, groq = setup_clients()
except Exception as e:
    st.error(f"Connection error: {e}")
    st.stop()

st.markdown("### Enter Motor Fault Details")

motor_type = st.text_input("Motor type", placeholder="Example: 3-phase induction motor")
symptoms = st.text_area("Observed symptoms", placeholder="Example: Excessive vibration and overheating")
readings = st.text_area("Available readings", placeholder="Example: Voltage, current, temperature")
feedback = st.text_area("Technician-confirmed cause or repair (optional)")

if st.button("🔍 Diagnose Motor Fault"):
    if not motor_type.strip() or not symptoms.strip():
        st.warning("Please enter motor type and symptoms.")
    else:
        try:
            with st.spinner("Recalling previous motor faults..."):
                query = f"Motor: {motor_type}. Symptoms: {symptoms}. Readings: {readings}"
                memories = hindsight.recall(
                    bank_id=BANK_ID,
                    query=query
                )

                past_cases = "\n".join(
                    item.text for item in memories.results
                ) or "No similar stored cases found."

            prompt = f"""
You are MotorMind AI, an industrial motor maintenance assistant.

Motor type: {motor_type}
Symptoms: {symptoms}
Readings: {readings}

Relevant previous cases from Hindsight:
{past_cases}

Provide:
1. Possible causes (clearly label as hypotheses).
2. Recommended inspection steps.
3. Electrical and mechanical checks.
4. Safety precautions.
5. What measurements should be collected next.

Never claim a hypothesis is a confirmed fault.
Do not recommend unsafe live electrical work.
"""

            with st.spinner("Generating diagnosis..."):
                response = groq.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3
                )

                diagnosis = response.choices[0].message.content

            st.markdown("### 🧠 Diagnosis")
            st.write(diagnosis)

            case_record = f"""
Motor type: {motor_type}
Symptoms: {symptoms}
Readings: {readings}
AI diagnosis (unconfirmed hypotheses): {diagnosis}
Technician-confirmed outcome: {feedback or "Not yet confirmed"}
"""
            hindsight.retain(
                bank_id=BANK_ID,
                content=case_record
            )

            st.success("Case saved to Hindsight memory!")

        except Exception as e:
            st.error(f"Something went wrong: {e}")

st.caption("AI suggestions are not a substitute for qualified electrical inspection.")
