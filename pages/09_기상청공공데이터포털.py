import datetime
from datetime import timedelta
import requests
import streamlit as st

# 페이지 설정
st.set_page_config(
    page_title="서울 성북구 돈암동 날씨 예보", page_icon="🌤️", layout="centered"
)

st.title("🌤️ 서울 성북구 돈암동 날씨 예보")
st.markdown("기상청 단기예보 API와 Streamlit Secrets를 활용한 날씨 웹앱입니다.")

# 1. API 키 확인
try:
  api_key = st.secrets["kma_api"]
except Exception:
  st.error(
      "⚠️ Streamlit Secrets에 `kma_api`가 설정되어 있지 않습니다."
      " 설정(Settings > Secrets)을 확인해 주세요."
  )
  st.stop()

# 성북구 돈암동 격자 좌표 (서울 기준 격자: nx=60, ny=127)
NX = 60
NY = 127


@st.cache_data(ttl=3600)  # 1시간 동안 캐시 유지
def get_weather_data(service_key, nx, ny):
  # 기상청 API는 하루 8번(02, 05, 08, 11, 14, 17, 20, 23시) 발표
  now = datetime.datetime.now()
  # API 제공 시각에 맞춰 base_time 설정 (매시 정각 기준 10분 이후 호출 권장)
  base_hours = [2, 5, 8, 11, 14, 17, 20, 23]

  # 현재 시간보다 이전의 가장 가까운 발표 시간 찾기
  current_hour = now.hour
  current_minute = now.minute

  target_hour = 2
  target_date = now

  # 자정~새벽 2시 10분 사이라면 전날 23시 데이터 사용
  if current_hour < 2 or (current_hour == 2 and current_minute < 10):
    target_date = now - timedelta(days=1)
    target_hour = 23
  else:
    for h in reversed(base_hours):
      if current_hour > h or (current_hour == h and current_minute >= 10):
        target_hour = h
        break
      if h == 2:
        target_date = now - timedelta(days=1)
        target_hour = 23

  base_date_str = target_date.strftime("%Y%m%d")
  base_time_str = f"{target_hour:02d}00"

  url = "http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst"
  params = {
      "serviceKey": service_key,
      "pageNo": "1",
      "numOfRows": "1000",
      "dataType": "JSON",
      "base_date": base_date_str,
      "base_time": base_time_str,
      "nx": nx,
      "ny": ny,
  }

  try:
    response = requests.get(url, params=params, timeout=10)
    data = response.json()

    if data["response"]["header"]["resultCode"] != "00":
      return None, f"API 에러: {data['response']['header']['resultMsg']}"

    items = data["response"]["body"]["items"]["item"]
    return items, None
  except Exception as e:
    return None, f"통신 에러 발생: {str(e)}"


# 데이터 가져오기
with st.spinner("기상청에서 최신 날씨 정보를 불러오는 중입니다..."):
  items, error = get_weather_data(api_key, NX, NY)

if error:
  st.error(error)
  st.stop()

# 데이터 가공
forecast_dict = {}
for item in items:
  f_date = item["fcstDate"]
  f_time = item["fcstTime"]
  category = item["category"]
  fcst_value = item["fcstValue"]

  if f_date not in forecast_dict:
    forecast_dict[f_date] = {}
  if f_time not in forecast_dict[f_date]:
    forecast_dict[f_date][f_time] = {}

  forecast_dict[f_date][f_time][category] = fcst_value

# 오늘 날짜 (YYYYMMDD)
today_str = datetime.datetime.now().strftime("%Y%m%d")

# 1. 오늘 날짜 기온 크게 표시 (현재 시간과 가장 가까운 기온 또는 오늘의 대표 기온)
st.subheader("📍 현재 / 오늘 주요 기온")
if today_str in forecast_dict:
  today_times = sorted(forecast_dict[today_str].keys())
  # 현재 시각과 가장 가까운 시간대 찾기
  current_time_str = datetime.datetime.now().strftime("%H00")
  target_t = today_times[0]
  for t in today_times:
    if t >= current_time_str:
      target_t = t
      break

  current_data = forecast_dict[today_str].get(target_t, {})
  current_tmp = current_data.get("TMP", "N/A")
  current_sky = current_data.get("SKY", "1")  # 1:맑음, 3:구름많음, 4:흐림
  current_pty = current_data.get("PTY", "0")  # 0:없음, 1:비, 2:비/눈, 3:눈 등

  sky_text = {"1": "☀️ 맑음", "3": "교 구름많음", "4": "☁️ 흐림"}.get(
      current_sky, "맑음"
  )
  if current_pty != "0":
    pty_text = {
        "1": "비 🌧️",
        "2": "비/눈 🌨️",
        "3": "눈 ❄️",
        "4": "소나기 🌦️",
    }.get(current_pty, "")
    sky_text = f"{pty_text}"

  col1, col2 = st.columns([1, 2])
  with col1:
    st.metric(
        label=f"오늘 ({today_str[4:6]}월 {today_str[6:]}일) 기준 기온",
        value=f"{current_tmp}℃",
    )
  with col2:
    st.info(f"**현재 하늘 상태:** {sky_text}\n\n**관측 기준 시간:** {target_t[:2]}시")
else:
  st.warning("오늘 날씨 데이터를 찾을 수 없습니다.")

st.markdown("---")

# 2. 지금부터 3일간의 예보 (아침, 정오, 저녁)
st.subheader("📅 향후 3일간 아침·정오·저녁 예보")

sorted_dates = sorted([d for d in forecast_dict.keys() if d >= today_str])[
    :3
]  # 오늘부터 3일간

target_times = {"0600": "🌅 아침 (06시)", "1200": "☀️ 정오 (12시)", "1800": "🌇 저녁 (18시)"}

for d_str in sorted_dates:
  # 날짜 형식 변환 (YYYYMMDD -> MM월 DD일)
  formatted_date = f"{d_str[4:6]}월 {d_str[6:]}일"
  st.markdown(f"### 🗓️ {formatted_date}")

  cols = st.columns(3)
  for idx, (t_code, t_label) in enumerate(target_times.items()):
    with cols[idx]:
      st.markdown(f"**{t_label}**")
      time_data = forecast_dict[d_str].get(t_code, {})

      if time_data:
        tmp = time_data.get("TMP", "-")
        sky = time_data.get("SKY", "1")
        pty = time_data.get("PTY", "0")
        pop = time_data.get("POP", "0")  # 강수확률

        weather_desc = {"1": "☀️ 맑음", "3": "⛅ 구름많음", "4": "☁️ 흐림"}.get(
            sky, "맑음"
        )
        if pty != "0":
          weather_desc = {
              "1": "🌧️ 비",
              "2": "🌨️ 비/눈",
              "3": "❄️ 눈",
              "4": "🌦️ 소나기",
          }.get(pty, weather_desc)

        st.write(f"🌡️ 기온: **{tmp}℃**")
        st.write(f"⛅ 날씨: {weather_desc}")
        st.write(f"☂️ 강수확률: {pop}%")
      else:
        st.write("데이터 없음")
  st.markdown("")
