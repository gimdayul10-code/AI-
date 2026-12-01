import streamlit as st
from openai import OpenAI, RateLimitError, APIError

# 페이지 기본 설정
st.set_page_config(
    page_title="AI 교육 소감문 작성기",
    page_icon="✍️",
    layout="wide"
)

# OpenAI 클라이언트 초기화 (Streamlit Secrets의 'gpt_api' 사용)
try:
    api_key = st.secrets["gpt_api"]
    client = OpenAI(api_key=api_key)
except KeyError:
    st.error("⚠️ Streamlit Secrets에 'gpt_api' 키가 설정되어 있지 않습니다. 설정에서 키를 추가해주세요.")
    st.stop()

# 5개 카테고리별 40개 단어 및 설명 데이터
WORD_CATEGORIES = {
    "1. 배움과 깨달음": [
        ("깨달음", "몰랐던 사실이나 이치를 알게 됨"),
        ("통찰", "예리한 관찰력으로 사물을 꿰뚫어 봄"),
        ("시야", "생각이나 바라보는 범위가 넓어짐"),
        ("관점", "사물이나 현상을 바라보는 태도나 방향"),
        ("성찰", "자기의 마음을 반성하고 깊이 살핌"),
        ("자각", "스스로 깨달아 앎"),
        ("영감", "창조적인 생각이나 자극을 받음"),
        ("배움", "새로운 지식이나 지혜를 얻음"),
    ],
    "2. 성장과 변화": [
        ("성장", "내면이나 역량이 한 단계 더 자람"),
        ("도약", "더 높은 단계로 힘차게 발전함"),
        ("발전", "더 나은 상태나 수준으로 나아감"),
        ("변화", "이전과 다른 모습으로 달라짐"),
        ("극복", "어려움이나 한계를 이겨냄"),
        ("전환점", "생각이나 방향이 바뀌는 계기"),
        ("밑거름", "앞으로의 성장을 돕는 바탕"),
        ("발판", "더 큰 목표를 향해 나아가는 토대"),
    ],
    "3. 태도와 과정": [
        ("열정", "어떤 일에 열렬한 애정을 가지고 집중함"),
        ("몰입", "깊이 파고들어 빠짐"),
        ("노력", "목적을 이루기 위해 몸과 마음을 다함"),
        ("인내", "괴로움이나 어려움을 참고 견딤"),
        ("도전", "어려운 일에 맞서 새로 시도함"),
        ("책임감", "맡은 일을 끝까지 해내려는 마음"),
        ("성실함", "정성스럽고 참된 태도"),
        ("끈기", "쉽게 포기하지 않고 버티는 힘"),
    ],
    "4. 협력과 관계": [
        ("소통", "서로 뜻이 통하여 오해가 없음"),
        ("협력", "힘을 합쳐 서로 도움"),
        ("배려", "상대방을 도와주거나 보살피려는 마음"),
        ("공감", "남의 감정이나 생각에 함께 느낌"),
        ("유대감", "서로 밀접하게 연결되어 있다는 느낌"),
        ("조화", "서로 잘 어울림"),
        ("격려", "용기나 의욕이 솟아나도록 북돋워 줌"),
        ("나눔", "가진 것을 다른 사람과 함께 함"),
    ],
    "5. 감사와 다짐": [
        ("감사", "고마움을 느낌"),
        ("보람", "어떤 일을 한 뒤에 얻는 좋은 결과나 만족감"),
        ("뿌듯함", "마음속에 기쁨과 자부심이 가득함"),
        ("소중함", "매우 귀중하게 여기는 마음"),
        ("가치", "사물이나 경험이 지니는 쓸모나 중요성"),
        ("다짐", "마음을 굳게 정함"),
        ("원동력", "어떤 일을 추진하게 하는 힘"),
        ("지표", "앞으로 나아갈 방향이나 기준"),
    ],
}

# 타이틀 및 안내
st.title("✍️ AI 교육 소감문 작성기")
st.markdown("교육명, 목표 글자수, 그리고 핵심 키워드를 선택하면 맞춤형 소감문을 작성해 드립니다.")
st.divider()

# 1. 기본 정보 입력 섹션
st.subheader("1️⃣ 교육 정보 및 글자수 입력")
col1, col2, col3 = st.columns([2, 1, 1])

with col1:
    edu_name = st.text_input(
        "어떤 교육의 소감문인가요? (필수)",
        placeholder="예: 2026년 신입사원 역량 강화 워크숍, 리더십 아카데미 등"
    )

with col2:
    char_limit = st.number_input(
        "목표 글자수 (자)",
        min_value=100,
        max_value=5000,
        value=500,
        step=50
    )

with col3:
    space_option = st.radio(
        "글자수 기준",
        ["공백 포함", "공백 제외"],
        horizontal=True
    )

st.divider()

# 2. 40개 단어 중 5~15개 선택 섹션
st.subheader("2️⃣ 소감문에 포함할 핵심 단어 선택 (최소 5개 ~ 최대 15개)")
st.caption("각 단어에 마우스를 올리면 뜻풀이를 볼 수 있습니다. 카테고리별로 원하는 단어를 체크해 주세요.")

selected_words = []

cols = st.columns(5)
for idx, (category, words) in enumerate(WORD_CATEGORIES.items()):
    with cols[idx]:
        st.markdown(f"**{category}**")
        for word, desc in words:
            if st.checkbox(word, key=f"word_{word}", help=desc):
                selected_words.append(word)

word_count = len(selected_words)
if word_count < 5:
    st.warning(f"현재 **{word_count}개** 선택됨 — 최소 **5개** 이상 선택해야 합니다. ({5 - word_count}개 더 선택해 주세요)")
elif word_count > 15:
    st.error(f"현재 **{word_count}개** 선택됨 — 최대 **15개**까지만 선택할 수 있습니다. ({word_count - 15}개를 해제해 주세요)")
else:
    st.success(f"현재 **{word_count}개** 선택됨: {', '.join(selected_words)}")

st.divider()

# 3. 선택사항: 간단한 소감 입력
st.subheader("3️⃣ 나만의 간단한 소감 메모 (선택사항)")
user_note = st.text_area(
    "교육 중 인상 깊었던 내용, 느낀 점, 에피소드 등을 자유롭게 적어주세요. (비워두셔도 AI가 자연스럽게 작성합니다)",
    placeholder="예: 조별 활동에서 팀원들과 의견을 조율하며 소통의 중요성을 느꼈고, 현업에 바로 적용할 수 있는 실무 팁을 많이 얻어 유익했습니다.",
    height=100
)

# 4. 생성 버튼 및 결과 출력
st.markdown("<br>", unsafe_allow_html=True)
generate_btn = st.button("✨ 소감문 생성하기", type="primary", use_container_width=True)

if generate_btn:
    if not edu_name.strip():
        st.error("🚨 교육명을 입력해 주세요!")
    elif word_count < 5 or word_count > 15:
        st.error("🚨 핵심 단어는 최소 5개에서 최대 15개까지 선택해야 합니다!")
    else:
        with st.spinner("선택하신 키워드를 바탕으로 정성껏 소감문을 작성하고 있습니다..."):
            try:
                system_prompt = (
                    "당신은 교육 참가자의 진심이 담긴 자연스럽고 완성도 높은 교육 소감문을 작성하는 전문 작가입니다. "
                    "지시된 교육명, 목표 글자수, 필수 포함 키워드, 그리고 사용자의 메모(있는 경우)를 자연스럽게 녹여내어 "
                    "기승전결이 뚜렷한 한 편의 완성된 소감문을 작성하세요. "
                    "단어를 기계적으로 나열하지 말고 문맥에 맞게 자연스럽게 활용하며, 정중하고 진솔한 어조(~했습니다, ~였습니다)를 유지하세요. "
                    "제목이나 부가 설명 없이 소감문 본문만 출력하세요."
                )

                user_prompt = f"""
- 교육명: {edu_name}
- 목표 글자수: {space_option} 약 {char_limit}자 내외 (목표 글자수에 최대한 가깝게 작성할 것)
- 반드시 포함해야 할 핵심 단어 ({word_count}개): {', '.join(selected_words)}
- 사용자 추가 메모: {user_note if user_note.strip() else '없음 (교육명과 선택한 키워드를 중심으로 자연스럽게 구성)'}
"""

                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.7,
                )

                result_text = response.choices[0].message.content.strip()
                
                len_with_space = len(result_text)
                len_without_space = len(result_text.replace(" ", "").replace("\n", ""))

                st.divider()
                st.subheader("🎉 완성된 교육 소감문")
                
                st.markdown(
                    f"""
                    <div style="background-color: #f8f9fa; padding: 20px; border-radius: 10px; border: 1px solid #e0e0e0; line-height: 1.8; font-size: 16px; color: #1f1f1f;">
                        {result_text.replace(chr(10), '<br>')}
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                
                st.caption(f"📊 작성된 글자수: **공백 포함 {len_with_space}자** / **공백 제외 {len_without_space}자**")

                col_copy, col_down = st.columns([3, 1])
                with col_copy:
                    with st.expander("📋 텍스트 복사하기 (우측 상단 복사 아이콘 클릭)"):
                        st.code(result_text, language=None)
                with col_down:
                    st.download_button(
                        label="💾 텍스트 파일(.txt) 다운로드",
                        data=result_text,
                        file_name=f"{edu_name}_소감문.txt",
                        mime="text/plain",
                        use_container_width=True
                    )

            except RateLimitError:
                st.error("🚨 **[Error 429]** OpenAI API 사용량 한도를 초과했거나 계정 잔액이 부족합니다. OpenAI 빌링 페이지를 확인해 주세요.")
            except APIError as e:
                st.error(f"🚨 OpenAI API 오류가 발생했습니다: {e}")
            except Exception as e:
                st.error(f"🚨 알 수 없는 오류가 발생했습니다: {e}")
