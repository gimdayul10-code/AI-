from openai import RateLimitError, APIError

try:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.7,
    )
    result_text = response.choices[0].message.content.strip()
    
except RateLimitError:
    st.error("🚨 **[Error 429]** OpenAI API 사용량 한도를 초과했거나 계정 잔액이 부족합니다. OpenAI 빌링 페이지를 확인해 주세요.")
except APIError as e:
    st.error(f"🚨 OpenAI API 오류가 발생했습니다: {e}")
except Exception as e:
    st.error(f"🚨 알 수 없는 오류가 발생했습니다: {e}")
    
