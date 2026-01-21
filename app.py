import streamlit as st
import FinanceDataReader as fdr
import pandas as pd
import numpy as np
from prophet import Prophet
import plotly.graph_objects as go
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup
from xgboost import XGBRegressor
from sklearn.ensemble import RandomForestRegressor

# --- [0. 보안 로직: MP7k9W2n] ---
def check_password():
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False
    if st.session_state["password_correct"]:
        return True

    st.set_page_config(page_title="🔒 STEALTH MODE", layout="centered")
    st.markdown("<style>.stApp { background-color: #ffffff; } h1 { text-align: center; font-weight: 900; }</style>", unsafe_allow_html=True)
    st.write("# 🏆 v22.6 STEALTH MODE")
    st.caption("Server Resource Optimized Version")
    
    password = st.text_input("보안 코드를 입력하세요", type="password")
    if st.button("시스템 접속"):
        if password == "MP7k9W2n":
            st.session_state["password_correct"] = True
            st.rerun()
        else:
            st.error("보안 코드가 일치하지 않습니다.")
    return False

if not check_password():
    st.stop()

# --- [1. 시스템 설정] ---
st.set_page_config(page_title="v22.6 The Stealth", layout="wide")
st.markdown("""
    <style>
    .stApp { background-color: #ffffff; color: #000000; font-family: 'Pretendard', sans-serif; }
    h1 { color: #000000; font-weight: 900; border-bottom: 5px solid #000000; padding-bottom: 10px; }
    .stMetric { background-color: #ffffff; border: 2px solid #000000; padding: 15px; box-shadow: 4px 4px 0px rgba(0,0,0,1); }
    .stButton>button { background-color: #000000; color: #ffffff; font-weight: 900; border-radius: 0; }
    [data-testid="stSidebar"] { background-color: #f8f9fa; border-right: 1px solid #000000; }
    </style>
    """, unsafe_allow_html=True)

# --- [2. 사이드바: 고성능 종목 변환기] ---
with st.sidebar:
    st.header("⚡ 종목 변환기")
    search_name = st.text_input("종목명 입력", key="side_search")
    if search_name:
        try:
            df_listing = fdr.StockListing('KRX')
            found = df_listing[df_listing['Name'].str.contains(search_name, na=False)]
            if not found.empty:
                for i in range(min(5, len(found))):
                    st.code(f"{found.iloc[i]['Name']}: {found.iloc[i]['Code']}")
        except:
            pass
    st.markdown("---")
    market_choice = st.radio("분석 시장", ["한국 (KRX)", "미국 (US)"])
    if st.button("로그아웃"):
        st.session_state["password_correct"] = False
        st.rerun()

# --- [3. 데이터 수집 엔진 (캐싱 적용)] ---
# @st.cache_data를 써서 한 번 불러온 데이터는 저장해둠 (서버 부하 감소)
@st.cache_data(ttl=600) 
def get_clean_data(symbol):
    # 날짜 계산
    now = datetime.now()
    delta = timedelta(days=1095) # 3년
    start_dt = now - delta
    start_date_str = start_dt.strftime('%Y-%m-%d')
    
    try:
        # 데이터 수집
        df = fdr.DataReader(symbol, start_date_str)
        if df is None or df.empty:
            return None
        
        df = df.reset_index()
        df_p = pd.DataFrame()
        
        # 첫 번째 컬럼을 날짜로 인식
        col_0 = df.iloc[:, 0]
        df_p['ds'] = pd.to_datetime(col_0).dt.tz_localize(None)
        
        if 'Close' in df.columns:
            df_p['y'] = df['Close']
        else:
            df_p['y'] = df.iloc[:, 4]
            
        return df_p.dropna()
    except:
        return None

# --- [4. AI 앙상블 엔진 (캐싱 적용 - 핵심)] ---
# 무거운 AI 연산 결과를 캐싱하여 CPU 사용량을 획기적으로 줄임
@st.cache_data(ttl=3600)
def run_ai_ensemble(df_p):
    # 1. Prophet
    m = Prophet(changepoint_prior_scale=0.15, daily_seasonality=True)
    m.fit(df_p)
    future = m.make_future_dataframe(periods=30)
    forecast = m.predict(future)
    
    # 2. ML (XGB, RF)
    idx_range = np.array(range(len(df_p)))
    X_train = idx_range.reshape(-1, 1)
    y_train = df_p['y'].values
    
    # 모델 가볍게 튜닝 (서버 차단 방지용)
    xgb_model = XGBRegressor(n_estimators=100, max_depth=3) 
    xgb_model.fit(X_train, y_train)
    
    rf_model = RandomForestRegressor(n_estimators=50, max_depth=5)
    rf_model.fit(X_train, y_train)
    
    # 예측
    p_val = float(forecast['yhat'].iloc[-1])
    
    next_step = np.array([[len(df_p)]])
    x_val = float(xgb_model.predict(next_step)[0])
    r_val = float(rf_model.predict(next_step)[0])
    
    return forecast, p_val, x_val, r_val

# --- [5. 신뢰 뉴스 필터] ---
def get_filtered_news(symbol):
    trusted = ['이데일리', '네이버', '토스', '매일경제', 'SBS', 'KBS', 'JTBC', 'KNN', 'MBC']
    news_list = []
    try:
        url = f"https://finance.naver.com/item/news_news.nhn?code={symbol}"
        res = requests.get(url, headers={'User-Agent':'Mozilla/5.0'})
        soup = BeautifulSoup(res.text, 'html.parser')
        titles = soup.select('.title a')
        infos = soup.select('.info')
        for t, i in zip(titles, infos):
            txt = i.text.strip()
            if any(src in txt for src in trusted):
                news_list.append(f"[{txt}] {t.text.strip()}")
    except:
        pass
    return news_list

# --- [6. 메인 UI] ---
st.title("🏆 v22.6 AI 주식 도우미 : STEALTH MODE")

us_map = {'애플':'AAPL', '테슬라':'TSLA', '엔비디아':'NVDA', '마이크로소프트':'MSFT', '아마존':'AMZN'}
user_input = st.text_input("종목코드 또는 티커 입력 (예: 005930, AAPL, 테슬라)", value="005930")

if st.button("스텔스 분석 시작"):
    target = us_map.get(user_input, user_input)
    
    # 캐싱된 데이터 함수 호출
    df_p = get_clean_data(target)
    
    if df_p is not None:
        with st.spinner("AI 엔진 가동 중... (서버 최적화)"):
            # 캐싱된 AI 함수 호출
            forecast, p_val, x_val, r_val = run_ai_ensemble(df_p)
            
            # 수식 분해 (에러 방지)
            sum_val = p_val + x_val + r_val
            final_price = sum_val / 3.0
            
            last_real_val = df_p['y'].iloc[-1]
            current_price = float(last_real_val)
            
            diff = final_price - current_price
            ror = (diff / current_price) * 100
            
            st.markdown("---")
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.subheader("📈 AI 통합 예측 차트")
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=df_p['ds'], y=df_p['y'], name='실제 주가', line=dict(color='black')))
                fig.add_trace(go.Scatter(x=forecast['ds'], y=forecast['yhat'], name='AI 예측', line=dict(color='red', dash='dot')))
                
                layout_opts = dict(l=10, r=10, t=10, b=10)
                fig.update_layout(template="plotly_white", margin=layout_opts)
                st.plotly_chart(fig, use_container_width=True)
                
                c1, c2 = st.columns(2)
                c1.metric("현재가", f"{current_price:,.2f}")
                c2.metric("AI 예상가", f"{final_price:,.2f}", delta=f"{ror:.2f}%")

            with col2:
                st.subheader("📰 신뢰 매체 속보")
                news = get_filtered_news(target)
                if news:
                    for n in news[:10]:
                        st.caption(n)
                else:
                    st.write("지정된 신뢰 매체 뉴스가 없습니다.")
    else:
        st.error("데이터 로드 실패. 잠시 후 다시 시도해주세요.")