# 시스템분석설계 미니프로젝트2 · 뉴스 대시보드
import base64
from pathlib import Path

import altair as alt
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from news_analysis import (
    COLLECTION_LIMITS,
    TEXT_FONT,
    build_analysis,
    keyword_counts,
    make_network,
    make_wordcloud,
    timeline_data,
)


st.set_page_config(
    page_title="뉴스 대시보드",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def apply_style() -> None:
    """프로젝트 /static 폴더의 NanumSquareNeo 글꼴과 단색 디자인을 적용합니다."""
    font_css = ""
    if TEXT_FONT.is_file():
        encoded = base64.b64encode(TEXT_FONT.read_bytes()).decode("ascii")
        # Streamlit의 정적 파일 제공 설정에 관계없이 로컬 글꼴을 적용합니다.
        font_css = (
            "@font-face { font-family: 'NanumSquareNeo'; "
            f"src: url('data:font/ttf;base64,{encoded}') format('truetype'); "
            "font-weight: normal; font-style: normal; }"
        )

    st.markdown(
        f"""
        <style>
        {font_css}
        html, body, .stApp,
        .stApp h1, .stApp h2, .stApp h3,
        .stApp p, .stApp label, .stApp button,
        .stApp input, .stApp textarea,
        .stApp [data-testid="stMarkdownContainer"],
        .stApp [data-testid="stMetric"],
        .stApp [data-testid="stDataFrame"] {{
            font-family: 'NanumSquareNeo', sans-serif !important;
        }}
        .block-container {{
            max-width: 1450px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }}
        .dashboard-header {{
            padding: 30px 38px;
            margin-bottom: 22px;
            border-radius: 16px;
            background-color: #19345B;
        }}
        .dashboard-header h1 {{
            margin: 0 0 10px;
            color: #FFFFFF;
            font-size: 2.2rem;
            font-weight: 700;
        }}
        .dashboard-header p {{
            margin: 0;
            color: #DFE9F7;
            font-size: 1rem;
        }}
        /* 카드, 폼, 데이터 컨테이너의 장식용 테두리 제거 */
        .stApp [data-testid="stVerticalBlockBorderWrapper"],
        .stApp [data-testid="stForm"],
        .stApp [data-testid="stMetric"] {{
            border: none !important;
            box-shadow: none !important;
        }}
        .metric-card {{
            min-height: 118px;
            padding: 22px 25px;
            border: none;
            border-radius: 14px;
            background-color: #EFF3F8;
        }}
        .metric-card .metric-label {{
            display: block;
            margin-bottom: 11px;
            font-size: 0.92rem;
            font-weight: 600;
        }}
        .metric-card .metric-value {{
            display: block;
            font-size: 1.95rem;
            line-height: 1.2;
            font-weight: 700;
        }}
        .metric-total {{ color: #203657; background-color: #EFF3F8; }}
        .metric-positive {{ color: #176B41; background-color: #E3F5EA; }}
        .metric-negative {{ color: #FFFFFF; background-color: #CF434D; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def chart_style(chart):
    """Altair 차트의 축과 제목에도 NanumSquareNeo 글꼴을 적용합니다."""
    return chart.configure_axis(
        labelFont="NanumSquareNeo",
        titleFont="NanumSquareNeo",
        labelFontSize=12,
        titleFontSize=12,
    ).configure_view(stroke=None)


def render_dashboard() -> None:
    apply_style()
    st.markdown(
        """
        <div class="dashboard-header">
            <h1>뉴스 대시보드</h1>
            <p>2026-2학기 시스템분석설계 미니프로젝트2</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not TEXT_FONT.is_file():
        st.warning("기본 글꼴을 찾지 못했습니다: /static/NanumSquareNeo-cBd.ttf")

    if "analysis" not in st.session_state:
        st.session_state.analysis = None

    # 1. 뉴스 검색 및 분석 설정
    st.subheader("뉴스 검색 및 분석 설정")
    with st.container(border=False):
        with st.form("news_search"):
            col1, col2, col3 = st.columns([3, 1.6, 1.3])
            with col1:
                keyword = st.text_input("검색 키워드", placeholder="검색할 뉴스 키워드를 입력하세요.")
            with col2:
                period = st.selectbox(
                    "분석 기간", ["전체", "오늘", "최근 7일", "최근 30일"], index=2,
                )
            with col3:
                limit = st.selectbox(
                    "최대 수집량", list(COLLECTION_LIMITS),
                    index=1, format_func=lambda value: f"{value}건",
                )
            submitted = st.form_submit_button("뉴스 검색 및 분석 시작", type="primary", width="stretch")

        if submitted:
            if not keyword.strip():
                st.warning("검색 키워드를 입력해 주세요.")
            else:
                try:
                    with st.spinner("뉴스를 수집하고 AI 감성 및 키워드를 분석하고 있습니다."):
                        payload = build_analysis(keyword.strip(), period, limit)
                    st.session_state.analysis = payload
                    if payload["articles"]:
                        st.success(f"뉴스 {len(payload['articles']):,}건을 수집했습니다.")
                    else:
                        st.warning("선택한 기간에 검색된 뉴스가 없습니다.")
                except Exception as exc:
                    st.error(f"뉴스 검색·분석 오류: {exc}")

    payload = st.session_state.analysis
    if not payload or not payload["articles"]:
        st.info("검색 키워드와 분석 기간을 입력한 뒤 분석을 시작해 주세요.")
        return

    articles = payload["articles"]
    stop_words = payload["stop_words"]
    for warning in payload["warnings"]:
        st.warning(warning)

    st.caption(
        f"검색어: {payload['keyword']} · 분석 기간: {payload['period']} "
        f"· 총 수집 기사: {len(articles):,}건"
    )

    # 2. 키워드·AI 감성 필터와 지표
    st.subheader("필터 및 지표")
    all_keywords = keyword_counts(articles, stop_words)
    with st.container(border=False):
        filter_col1, filter_col2 = st.columns(2)
        with filter_col1:
            keyword_filter = st.selectbox("키워드", ["전체"] + list(all_keywords))
        with filter_col2:
            sentiments = ["전체"] + [
                value for value in ("긍정", "부정", "중립", "미분석")
                if any(article["sentiment"] == value for article in articles)
            ]
            sentiment_filter = st.selectbox("AI 감성", sentiments)

    filtered = [
        article for article in articles
        if (keyword_filter == "전체" or keyword_filter in article["terms"])
        and (sentiment_filter == "전체" or article["sentiment"] == sentiment_filter)
    ]
    analyzed = [
        article for article in filtered
        if article["sentiment"] in ("긍정", "부정", "중립")
    ]
    positive_ratio = (
        f"{sum(a['sentiment'] == '긍정' for a in analyzed) / len(analyzed):.1%}"
        if analyzed else "—"
    )
    negative_ratio = (
        f"{sum(a['sentiment'] == '부정' for a in analyzed) / len(analyzed):.1%}"
        if analyzed else "—"
    )

    metric1, metric2, metric3 = st.columns(3)
    for column, card_class, label, value in [
        (metric1, "metric-total", "수집 기사 수", f"{len(filtered):,}건"),
        (metric2, "metric-positive", "긍정 기사 비율", positive_ratio),
        (metric3, "metric-negative", "부정 기사 비율", negative_ratio),
    ]:
        with column:
            st.markdown(
                f'<div class="metric-card {card_class}">'
                f'<span class="metric-label">{label}</span>'
                f'<strong class="metric-value">{value}</strong></div>',
                unsafe_allow_html=True,
            )
    st.caption("지표는 필터가 적용된 기사 기준이며, 감성 비율은 AI 감성 분류가 완료된 기사를 분모로 계산합니다.")

    if not filtered:
        st.info("현재 필터에 해당하는 기사가 없습니다. 필터를 변경해 주세요.")
        return

    # 3. 기사량 추이 (급증 시점 표시 없음)
    st.divider()
    st.subheader("기사량 추이")
    timeline = timeline_data(filtered, payload["period"])
    # 전체 구간은 그대로 그리되 X축 눈금은 처음·마지막을 포함해 최대 10개만 표시
    time_labels = timeline["구간"].tolist()
    tick_count = min(len(time_labels), 10)
    tick_indices = sorted({
        round(i * (len(time_labels) - 1) / (tick_count - 1))
        for i in range(tick_count)
    }) if tick_count > 1 else [0]
    tick_labels = [time_labels[i] for i in tick_indices]
    with st.container(border=False):
        trend = alt.Chart(timeline).mark_line(
            point=True, strokeWidth=3, color="#245CE8",
        ).encode(
            x=alt.X(
                "구간:N", title="시간", sort=time_labels,
                axis=alt.Axis(values=tick_labels, labelAngle=-35),
            ),
            y=alt.Y("기사 수:Q", title="기사 수"),
            tooltip=["구간:N", "기사 수:Q"],
        ).properties(height=290)
        st.altair_chart(chart_style(trend), width="stretch")

    # 4. 키워드 분포 및 연관 관계
    st.divider()
    st.subheader("키워드 분포 및 연관 관계")
    counts = keyword_counts(filtered, stop_words)

    col_cloud, col_top = st.columns([1.2, 1])
    with col_cloud:
        with st.container(border=False):
            st.markdown("**워드클라우드**")
            try:
                fig = make_wordcloud(filtered, stop_words)
                if fig is None:
                    st.info("표시할 키워드가 없습니다.")
                else:
                    st.pyplot(fig, width="stretch")
                    plt.close(fig)
            except (OSError, ValueError) as exc:
                st.warning(f"워드클라우드 생성 실패: {exc}")

    with col_top:
        with st.container(border=False):
            st.markdown("**상위 키워드 TOP 15**")
            if counts:
                top_data = pd.DataFrame(
                    counts.most_common(15), columns=["키워드", "등장 횟수"],
                )
                top_chart = alt.Chart(top_data).mark_bar(
                    cornerRadiusEnd=4,
                ).encode(
                    x=alt.X("등장 횟수:Q", title="등장 횟수"),
                    y=alt.Y("키워드:N", sort="-x", title=None),
                    color=alt.Color(
                        "등장 횟수:Q",
                        scale=alt.Scale(range=["#D4E0F2", "#132B65"]),
                        legend=None,
                    ),
                    tooltip=["키워드:N", "등장 횟수:Q"],
                ).properties(height=360)
                st.altair_chart(chart_style(top_chart), width="stretch")
            else:
                st.info("표시할 키워드가 없습니다.")

    col_network, col_sentiment = st.columns(2)
    with col_network:
        with st.container(border=False):
            st.markdown("**키워드 공동 등장 네트워크**")
            st.caption("같은 기사 제목·요약문에 등장한 단어의 연결 관계입니다.")
            try:
                fig = make_network(filtered, stop_words)
                if fig is None:
                    st.info("공동 등장 관계를 찾지 못했습니다.")
                else:
                    st.pyplot(fig, width="stretch")
                    plt.close(fig)
            except (OSError, ValueError) as exc:
                st.warning(f"공동 등장 네트워크 생성 실패: {exc}")

    with col_sentiment:
        with st.container(border=False):
            st.markdown("**긍정·부정 키워드 TOP 5**")
            st.caption("각 감성으로 분류된 기사에서 자주 등장한 단어입니다(단어 자체의 감성 아님).")
            pos_col, neg_col = st.columns(2)
            for box, sentiment, heading, palette in [
                (pos_col, "긍정", "긍정 키워드 5개", ["#C8EBD1", "#126C3B"]),
                (neg_col, "부정", "부정 키워드 5개", ["#F8C9CB", "#A51F30"]),
            ]:
                with box:
                    st.markdown(f"**{heading}**")
                    subset = [a for a in filtered if a["sentiment"] == sentiment]
                    top_five = keyword_counts(subset, stop_words).most_common(5)
                    if not top_five:
                        st.info("해당 감성의 키워드가 없습니다.")
                        continue
                    donut_data = pd.DataFrame(top_five, columns=["키워드", "빈도"])
                    base = alt.Chart(donut_data).encode(
                        theta=alt.Theta("빈도:Q", stack=True),
                        detail=alt.Detail("키워드:N"),
                        order=alt.Order("빈도:Q", sort="descending"),
                    )
                    donut = base.mark_arc(innerRadius=55, outerRadius=95).encode(
                        color=alt.Color(
                            "빈도:Q",
                            scale=alt.Scale(range=palette),
                            legend=None,
                        ),
                        tooltip=["키워드:N", "빈도:Q"],
                    )
                    labels = base.mark_text(
                        radius=111, font="NanumSquareNeo", fontSize=11,
                        color="#26364B",
                    ).encode(text="키워드:N")
                    st.altair_chart(
                        (donut + labels).properties(height=280),
                        width="stretch",
                    )

    # 5. 주제 카테고리별 기사 분포
    st.divider()
    st.subheader("주제 카테고리별 기사 분포")
    topic_counts = pd.Series([a["topic"] for a in filtered]).value_counts()
    topic_data = topic_counts.rename_axis("주제").reset_index(name="기사 수")
    leading_topic = topic_data.iloc[0]["주제"]  # 동률일 때 첫 카테고리만 강조
    with st.container(border=False):
        topic_chart = alt.Chart(topic_data).mark_bar(
            cornerRadiusEnd=4,
        ).encode(
            x=alt.X("기사 수:Q", title="기사 수"),
            y=alt.Y("주제:N", sort="-x", title=None),
            color=alt.condition(
                alt.datum["주제"] == leading_topic,
                alt.value("#245CE8"), alt.value("#D7E7FA"),
            ),
            tooltip=["주제:N", "기사 수:Q"],
        ).properties(height=270)
        st.altair_chart(chart_style(topic_chart), width="stretch")

    # 6. 기사 피드: 요청한 6개 열만 표시
    st.divider()
    st.subheader("기사 피드")
    feed_data = pd.DataFrame(
        [
            {
                "날짜": article["date"],
                "기사제목": article["title"],
                "언론사/출처": article["publisher"],
                "주제": article["topic"],
                "감성": article["sentiment"],
                "기사 원문 바로가기": article["link"],
            }
            for article in filtered
        ],
        columns=["날짜", "기사제목", "언론사/출처", "주제", "감성", "기사 원문 바로가기"],
    )
    st.dataframe(
        feed_data,
        hide_index=True,
        width="stretch",
        height=390,
        column_config={
            "기사제목": st.column_config.TextColumn("기사제목", width="large"),
            "기사 원문 바로가기": st.column_config.LinkColumn(
                "기사 원문 바로가기", display_text="원문 열기",
            ),
        },
    )
    st.caption("기사 감성과 주제는 검색 결과의 제목·요약문 기반 분석이며, 기사량은 네이버 검색 API의 수집 표본 기준입니다.")


if __name__ == "__main__":
    render_dashboard()
