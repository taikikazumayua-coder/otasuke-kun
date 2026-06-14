import streamlit as st
import sqlite3
import pandas as pd
import numpy as np

# =========================================================
# ⚙️ 1. ページ設定とカスタムCSS（デザインのクオリティ向上）
# =========================================================
st.set_page_config(
    page_title="お助けくん - エージェント支援プラットフォーム",
    page_icon="🤖",
    layout="wide"
)

st.markdown("""
<style>
    .main-title { font-size: 24pt !important; font-weight: bold; color: #1E3A8A; margin-bottom: 5px; }
    .status-badge { background-color: #E0F2FE; color: #0369A1; padding: 6px 12px; border-radius: 20px; font-weight: bold; font-size: 10pt; }
    
    /* ゲーミフィケーション・コンテナの共通デザイン */
    .gamify-card { color: white; padding: 22px; border-radius: 12px; text-align: center; box-shadow: 0 4px 6px rgba(0,0,0,0.1); font-weight: bold; height: 140px; }
    
    /* バッジのON/OFFデザイン */
    .badge-on { background-color: #FEF3C7; border: 2px solid #F59E0B; color: #92400E; padding: 12px; border-radius: 8px; text-align: center; font-weight: bold; font-size: 11pt; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }
    .badge-off { background-color: #F3F4F6; border: 2px dashed #D1D5DB; color: #9CA3AF; padding: 12px; border-radius: 8px; text-align: center; font-size: 11pt; opacity: 0.7; }
    
    .coach-box { background-color: #F0FDF4; border-left: 5px solid #16A34A; padding: 15px; border-radius: 4px; margin-bottom: 20px; }
    .alert-box { background-color: #FEF2F2; border-left: 5px solid #DC2626; padding: 15px; border-radius: 4px; margin-bottom: 20px; }
</style>
""", unsafe_allow_html=True)

# =========================================================
# 🗃️ 2. バックエンド（SQLite）からのデータ抽出処理
# =========================================================
db_name = "otasuke_data.db"
conn = sqlite3.connect(db_name)
cursor = conn.cursor()

st.sidebar.markdown("### 👤 エージェント情報")
agent_id = st.sidebar.selectbox("ログインエージェント", ["Agent_A", "Agent_B", "Agent_C"])

# 【SQL①】リアルタイムKPI集計
kpi_sql = f"""
SELECT 
    AVG(talk_time + acw_time) AS aht,
    AVG(talk_time) AS talk,
    AVG(acw_time) AS acw,
    (SUM(is_connected) * 100.0 / COUNT(*)) AS response_rate,
    SUM(is_converted) AS conversions
FROM (
    SELECT talk_time, acw_time, is_connected, is_converted 
    FROM call_logs 
    WHERE agent_id = '{agent_id}' 
    ORDER BY id DESC 
    LIMIT 5
);
"""
cursor.execute(kpi_sql)
current_kpi = cursor.fetchone()

if current_kpi and current_kpi[0] is not None:
    db_aht = round(current_kpi[0], 1)
    db_talk = round(current_kpi[1], 1)
    db_acw = round(current_kpi[2], 1)
    db_response_rate = round(current_kpi[3], 1)
    db_conversions = current_kpi[4]
    has_data = True  
else:
    db_aht, db_talk, db_acw, db_response_rate, db_conversions = 0.0, 0.0, 0.0, 0.0, 0
    has_data = False 

# 【SQL②】休日偏り傾向分析
trend_sql = f"""
SELECT 
    CASE strftime('%w', work_date)
        WHEN '0' THEN '日曜日' WHEN '1' THEN '月曜日' WHEN '2' THEN '火曜日'
        WHEN '3' THEN '水曜日' WHEN '4' THEN '木曜日' WHEN '5' THEN '金曜日' WHEN '6' THEN '土曜日'
    END AS 曜日,
    COUNT(*) AS 休み回数
FROM attendance_logs
WHERE agent_id = '{agent_id}' AND (status = '欠勤' OR status = '有休')
GROUP BY 曜日 ORDER BY 休み回数 DESC LIMIT 1;
"""
cursor.execute(trend_sql)
trend_res = cursor.fetchone()
worst_weekday = trend_res[0] if trend_res else "なし"
worst_count = trend_res[1] if trend_res else 0

# =========================================================
# 🧠 3. ゲーミフィケーション＆AIお助け判定ロジック（最終調整）
# =========================================================
is_slump = has_data and (db_aht > 300.0)

# 🏆 ① 総合スコア & ランク計算法（企画書完全連動）
if not has_data:
    total_score = 0
    rank_title = "🔰 ROOKIE"
    rank_css = "background: linear-gradient(135deg, #6B7280, #9CA3AF);" # スタイリッシュグレー
else:
    # 過去の実績貢献度をベースに、今日のKPIを加点するエージェント応援型ロジック
    aht_bonus = 20 if db_aht <= 300 else 5
    rr_bonus = 20 if db_response_rate >= 80 else 10
    cv_bonus = db_conversions * 10
    
    total_score = min(100, 60 + aht_bonus + rr_bonus + cv_bonus)
    
    # 企画書の英語ランク（エンブレムカラー）をマッピング
    if total_score >= 95:
        rank_title = "👑 MASTER"
        rank_css = "background: linear-gradient(135deg, #6B21A8, #4C1D95);" # パープル
    elif total_score >= 90:
        rank_title = "💎 PLATINUM"
        rank_css = "background: linear-gradient(135deg, #06B6D4, #0891B2);" # シアン
    elif total_score >= 75:
        rank_title = "🏆 GOLD"
        rank_css = "background: linear-gradient(135deg, #F59E0B, #D97706);" # ゴールド
    elif total_score >= 50:
        rank_title = "🥈 SILVER"
        rank_css = "background: linear-gradient(135deg, #94A3B8, #475569);" # シルバー
    else:
        rank_title = "🥉 BRONZE"
        rank_css = "background: linear-gradient(135deg, #B45309, #78350F);" # ブロンズ

# 🥇 ② バッジ獲得条件
badge_acw = has_data and (db_acw <= 50.0)      
badge_conv = has_data and (db_conversions >= 3) 
badge_rr = has_data and (db_response_rate >= 85.0) 

# =========================================================
# 🎨 4. フロントエンド表示（レイアウト最適化版）
# =========================================================
col_header_left, col_header_right = st.columns([2, 1])
with col_header_left:
    st.markdown('<div class="main-title">AIエージェント支援プラットフォーム「お助けくん」</div>', unsafe_allow_html=True)
    st.caption("〜データドリブン標準化サイクルを現場で実現する〜")
with col_header_right:
    st.markdown(f'<div style="text-align: right; margin-top: 15px;"><span class="status-badge">● リアルタイム同期 : {agent_id}</span></div>', unsafe_allow_html=True)

st.markdown("---")

# 📊 総合スコア＆ランクエンブレム（横並びで美しく配置）
col_score, col_rank = st.columns(2)
with col_score:
    st.markdown(f"""
    <div class="gamify-card" style="background: linear-gradient(135deg, #1E3A8A, #3B82F6);">
        <div style="font-size: 11pt; text-transform: uppercase; letter-spacing: 2px; opacity: 0.9;">本日の総合パフォーマンススコア</div>
        <div style="font-size: 34pt; font-weight: bold; margin: 0px 0;">{total_score} <span style="font-size: 18pt;">点</span></div>
        <div style="font-size: 9pt; opacity: 0.8; font-weight: normal;">※AHT・応答率・成約バランスから自動算出</div>
    </div>
    """, unsafe_allow_html=True)

with col_rank:
    st.markdown(f"""
    <div class="gamify-card" style="{rank_css}">
        <div style="font-size: 11pt; text-transform: uppercase; letter-spacing: 2px; opacity: 0.9;">現在の所属ランク</div>
        <div style="font-size: 34pt; font-weight: bold; margin: 0px 0;">{rank_title}</div>
        <div style="font-size: 9pt; opacity: 0.8; font-weight: normal;">数字で縛るのではなく、数字で動けるセンターへ</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# 🤖 AIコーチ機能エリア
st.markdown("### 🤖 本日のAIコーチング・示唆")
if not has_data:
    st.info(f"💡 {agent_id} の本日の応対データはまだ登録されていません。通話が開始されると自動的に集計が始まります。")
elif not is_slump:
    st.markdown(f"""
    <div class="coach-box">
        <h4 style="margin-top:0; color:#15803D;">👍 素晴らしいペースです！</h4>
        <p style="margin-bottom:0; font-size:11pt;">
            現在の平均AHTは {db_aht}秒 と目標をクリアしています。後処理時間（ACW）が短く抑えられているのが好調の推移です。最高ランクの維持を目指して、その調子で進めましょう！
        </p>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown(f"""
    <div class="alert-box">
        <h4 style="margin-top:0; color:#B91C1C;">⚠️ AIコーチからのアドバイス（自動データ検知）</h4>
        <p style="font-size:11pt; margin-bottom: 10px;">
            リアルタイム解析により、直近の<b>平均AHTが {db_aht}秒（うち後処理: {db_acw}秒）と、チーム目標の300秒を大幅に超過</b>していることが検知されました。
        </p>
        <p style="font-size:11pt; margin-bottom: 10px;">
            また、過去の勤怠分析によると、あなたは<b>【{worst_weekday}】</b>に体調を崩しやすい傾向（過去休み回数: {worst_count}回）があります。
        </p>
        <p style="font-size:11pt; font-weight: bold; color: #B91C1C;">
            品質低下やバーンアウトを防ぐため、無理をせず、シフトマッチングアプリから有休申請や休日調整を行うことを推奨します。
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    st.link_button(
        f"🔗 スマホdeシフトマッチングアプリを開いて【{worst_weekday}】のシフトを調整する", 
        "https://example.com/shift-matching-app", 
        type="primary"
    )

st.markdown("---")

# 📊 リアルタイムKPIパフォーマンスエリア
st.markdown("### 📊 本日の短期KPIパフォーマンス（DB連携）")
col1, col2, col3, col4 = st.columns(4)

with col1:
    if not has_data:
        st.metric(label="AHT（目標: 300秒）", value="-- 秒", delta="データなし")
    elif not is_slump:
        st.metric(label="AHT（目標: 300秒）", value=f"{db_aht}秒", delta=f"{round(300 - db_aht, 1)}秒クリア")
    else:
        st.metric(label="AHT（目標: 300秒）", value=f"{db_aht}秒", delta=f"+{round(db_aht - 300, 1)}秒超過（要改善）", delta_color="inverse")

with col2:
    if not has_data:
        st.metric(label="応答率（目標: 90%）", value="-- %", delta="データなし")
    else:
        st.metric(label="応答率（目標: 90%）", value=f"{db_response_rate}%", delta=f"{round(db_response_rate - 90, 1)}%", delta_color="normal" if db_response_rate >= 90 else "inverse")

with col3:
    st.metric(label="CSスコア（目標: 80）", value="71" if has_data else "--", delta="-9 (低下傾向)" if has_data else "データなし", delta_color="inverse")

with col4:
    st.metric(label="本日の成約数", value=f"{db_conversions}件" if has_data else "0件", delta="+3件" if has_data else "データなし")

st.markdown("---")

# 🏅 バッジ制度エリア
st.markdown("### 🏅 本日の獲得バッジ（トロフィールーム）")
col_b1, col_b2, col_b3 = st.columns(3)

with col_b1:
    if badge_acw:
        st.markdown('<div class="badge-on">🥇 ACWの達人<br><span style="font-size:9pt;font-weight:normal;">後処理50秒以下を達成！</span></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="badge-off">🔒 ACWの達人<br><span style="font-size:9pt;">獲得条件: 平均後処理50秒以下</span></div>', unsafe_allow_html=True)

with col_b2:
    if badge_conv:
        st.markdown('<div class="badge-on">🎯 成約マスター<br><span style="font-size:9pt;font-weight:normal;">本日の成約3件以上達成！</span></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="badge-off">🔒 成約マスター<br><span style="font-size:9pt;">獲得条件: 本日成約3件以上</span></div>', unsafe_allow_html=True)

with col_b3:
    if badge_rr:
        st.markdown('<div class="badge-on">🚀 応答率の守護神<br><span style="font-size:9pt;font-weight:normal;">応答率85%以上を維持！</span></div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="badge-off">🔒 応答率の守護神<br><span style="font-size:9pt;">獲得条件: 応答率85%以上</span></div>', unsafe_allow_html=True)

st.markdown("---")

# 📈 週次トレンドエリア
st.markdown("### 📈 対応品質・生産性の週次")
if has_data:
    chart_data = pd.DataFrame(
        np.random.randn(7, 3) * [10, 2, 5] + [290, 88, 80],
        columns=['AHT(秒)', '応答率(%)', 'CSスコア'],
        index=['月', '火', '水', '木', '金', '土', '日']
    )
    st.line_chart(chart_data)
else:
    st.warning("📊 過去のトレンドデータが蓄積されていません。")

conn.close()
st.caption("© 2026 エージェント支援プラットフォーム お助けくん プロトタイプ V2.1 (決定版)")