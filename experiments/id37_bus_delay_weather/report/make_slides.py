"""ID-37 の発表資料（PowerPoint と PDF）を作る。

使い方: /opt/homebrew/bin/python3 report/make_slides.py
（python-pptx と LibreOffice の soffice が必要。数値は results/ から読む）
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import (XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION,
                             XL_TICK_MARK)
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "results"
S = json.loads((RES / "d75" / "summary.json").read_text())

NAVY, BLUE, RED = RGBColor(0x17, 0x2A, 0x46), RGBColor(0x2F, 0x6D, 0xB5), RGBColor(0xC6, 0x4B, 0x45)
GRAY, LIGHT, WHITE = RGBColor(0x5F, 0x6B, 0x7A), RGBColor(0xF1, 0xF4, 0xF8), RGBColor(0xFF, 0xFF, 0xFF)
FONT = "YuGothic"   # PowerPoint と LibreOffice の両方で使える日本語フォント

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)


def style(run, size, color=NAVY, bold=False):
    run.font.size, run.font.bold, run.font.name = Pt(size), bold, FONT
    run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    ea = rpr.find(qn("a:ea"))          # 日本語フォントも指定する
    if ea is None:
        ea = rpr.makeelement(qn("a:ea"), {})
        rpr.find(qn("a:latin")).addnext(ea)
    ea.set("typeface", FONT)


def text(slide, x, y, w, h, lines, size=20, color=NAVY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, gap=8):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    for i, line in enumerate(lines if isinstance(lines, list) else [lines]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment, p.space_after = align, Pt(gap)
        r = p.add_run()
        r.text = line
        style(r, size, color, bold)
    return box


def rect(slide, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def page(title, lead=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    rect(s, 0, 0, 0.18, 7.5, BLUE)
    text(s, 0.7, 0.4, 12, 0.8, title, 30, bold=True)
    if lead:
        text(s, 0.7, 1.22, 12, 0.5, lead, 17, GRAY)
    text(s, 12.3, 6.95, 0.8, 0.3, str(len(prs.slides)), 12, GRAY, align=PP_ALIGN.RIGHT)
    return s


def table(slide, x, y, widths, rows, size=16, row_h=0.5):
    t = slide.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y),
                               Inches(sum(widths)), Inches(row_h * len(rows))).table
    for j, w in enumerate(widths):
        t.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = NAVY if i == 0 else (LIGHT if i % 2 else WHITE)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.text_frame.text = ""
            r = c.text_frame.paragraphs[0].add_run()
            r.text = v
            style(r, size, WHITE if i == 0 else NAVY, i == 0)


def bar(slide, x, y, w, h, cats, vals, fmt, colors=None, size=12):
    """正の値だけの棒グラフ（PowerPoint のグラフとして作る）。"""
    data = CategoryChartData()
    data.categories = cats
    data.add_series("秒", vals)
    ch = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y),
                                Inches(w), Inches(h), data).chart
    ch.has_legend = False
    ch.has_title = False
    ch.font.size, ch.font.name = Pt(size), FONT
    ch.value_axis.has_major_gridlines = False
    # 軸を消すと LibreOffice で負の値が上向きになるため、軸は残して目盛だけ消す
    ax = ch.value_axis
    ax.minimum_scale, ax.maximum_scale = min(0, min(vals) * 1.3), max(vals) * 1.15
    # 向きの指定がないと LibreOffice が負の値を正しく描かないので明示する
    scaling = ax._element.find(qn("c:scaling"))
    if scaling.find(qn("c:orientation")) is None:
        o = scaling.makeelement(qn("c:orientation"), {"val": "minMax"})
        scaling.insert(0, o)
    ax.tick_label_position = XL_TICK_LABEL_POSITION.NONE
    ax.major_tick_mark = XL_TICK_MARK.NONE
    ax.format.line.fill.background()
    ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    plot = ch.plots[0]
    plot.gap_width = 60
    plot.has_data_labels = True
    plot.data_labels.number_format, plot.data_labels.number_format_is_linked = fmt, False
    plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    ser = plot.series[0]
    ser.invert_if_negative = False
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = BLUE
    for i, c in enumerate(colors or []):
        pt = ser.points[i].format.fill
        pt.solid()
        pt.fore_color.rgb = c


# 1. 表紙
s = prs.slides.add_slide(prs.slide_layouts[6])
rect(s, 0, 0, 13.333, 7.5, NAVY)
text(s, 1, 2.0, 11.3, 1.0, "雨の日、都営バスは遅れるのか", 44, WHITE, True)
text(s, 1, 3.3, 11.3, 0.6, "ID-37 バス遅延×天気　最終報告（データの収集方法と分析結果）", 22, WHITE)
text(s, 1, 5.4, 11.3, 0.5, "2026年12月15日　／　収集期間 2026年10月2日〜12月15日", 16, WHITE)

# 2. 結論
s = page("結論：雨のときは、平均で30秒弱遅い傾向", "路線・日付・曜日×時間帯の違いを調整した、雨あり−雨なしの差（74日）")
for x, big, cap in [(0.7, "+28秒", "平均の遅れ"), (4.75, "+3.9pt", "5分を超えて遅れる割合"), (8.8, "+27秒", "後半のデータだけでも再現")]:
    rect(s, x, 2.1, 3.8, 2.5, LIGHT)
    text(s, x, 2.4, 3.8, 1.2, big, 54, BLUE, True, PP_ALIGN.CENTER)
    text(s, x, 3.8, 3.8, 0.5, cap, 18, align=PP_ALIGN.CENTER)
text(s, 0.7, 5.2, 12, 1.4, [
    "ただし、同じ日・路線・時間帯どうしを直接比べると差は +5秒",
    "差の大きさは比べ方で変わり、雨が原因とまでは確認できていない"], 20, RED, True)

# 3. 収集の流れ
s = page("データの収集方法", "過去データが提供されないため、5分おきに取得して手元に蓄積した")
for x, head, body in [
        (0.7, "① 取得（5分おき）", ["ODPT：都営バスの位置情報", "ODPT：時刻表", "気象庁アメダス：10分降水量"]),
        (4.85, "② 突き合わせ", ["遅れ＝実際の発車時刻−予定時刻", "バス停に最も近い観測点の降水量を付ける"]),
        (9.0, "③ 蓄積", ["1観測を1行としてCSVに追記", "約354万件（重複を含む）", "集計値だけを公開ページに掲載"])]:
    rect(s, x, 2.0, 3.65, 0.75, NAVY)
    text(s, x, 2.0, 3.65, 0.75, head, 19, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    rect(s, x, 2.75, 3.65, 2.7, LIGHT)
    text(s, x + 0.15, 2.95, 3.35, 2.4, body, 17, gap=14)
for x in (4.42, 8.57):
    rect(s, x, 2.18, 0.36, 0.4, BLUE, MSO_SHAPE.RIGHT_ARROW)
text(s, 0.7, 5.8, 12, 0.9, [
    "定期実行は Mac の launchd。スリープ中やネット未接続の時間は取得できず、間隔は不規則",
    "ODPTのバス情報には遅延秒数の項目がないため、遅れは自分で計算した"], 15, GRAY)

# 4. 収集実績
s = page("収集できたデータ", "解析対象は 2026年10月2日〜12月14日の74日")
table(s, 0.7, 2.0, [3.2, 2.4], [
    ["項目", "値"],
    ["到着（重複を除く）", f"{S['events']:,}件"],
    ["日数", f"{S['days']}日"],
    ["系統", f"{S['routes']}系統"],
    ["バス停（のりば）", f"{S['stops']:,}か所"],
    ["雨のときの到着", f"{S['rain_events']:,}件"],
    ["うち10分で1mm以上", f"{S['rain_1mm']:,}件"],
    ["遅れの中央値", f"{S['median_all']:.0f}秒"],
])
text(s, 6.9, 1.9, 5.7, 0.4, "調整しない場合の平均の遅れ（秒）", 16, bold=True)
bar(s, 6.9, 2.3, 5.7, 4.2, ["雨なし", "雨あり"], [S["mean_dry"], S["mean_rain"]], '0"秒"', [GRAY, BLUE], 16)

# 5. 解析方法
s = page("分析の方法", "雨以外の違いをできるだけ取り除いてから比べる")
table(s, 0.7, 2.0, [3.3, 8.6], [
    ["手順", "内容"],
    ["重複を除く", "同じ車両・バス停・予定時刻は最後の観測を使う"],
    ["外れ値をそろえる", "遅れを下位0.5%〜上位99.5%（−34〜1655秒）の範囲に収める"],
    ["違いを取り除く", "路線、日付、曜日×時間帯ごとの平均的な差（固定効果）を引く"],
    ["比べる", "雨あり（10分降水量が0より多い）と雨なしの差を回帰で推定"],
    ["ばらつきの評価", "同じ日の観測はまとめて扱う（日付クラスタ頑健標準誤差）"],
], 17, 0.65)
text(s, 0.7, 6.2, 12, 0.5, "t値は、おおむね2を超えると偶然だけでは説明しにくいとされる目安", 14, GRAY)

# 6. 主な結果
s = page("主な結果：データを倍にしても傾向は残った", "雨あり−雨なし（路線・日付・曜日×時間帯を調整）")
table(s, 0.7, 2.0, [3.9, 2.7, 2.7, 2.6], [
    ["指標", "予備解析（35日）", "最終（74日）", "11/6以降のみ"],
    ["平均の遅れ・全日", "+25秒（t=3.3）", "+28秒（t=4.3）", "+27秒（t=3.3）"],
    ["平均の遅れ・平日", "+30秒（t=3.8）", "+29秒（t=4.1）", "+28秒（t=3.0）"],
    ["5分超の割合・全日", "+3.5pt", "+3.9pt", "+3.7pt"],
    ["10分で1mm以上の雨", "+42秒（t=1.7）", "+46秒（t=3.3）", "+44秒（t=2.3）"],
], 17, 0.65)
text(s, 0.7, 5.7, 12, 0.9, [
    "「11/6以降のみ」は、予備解析（11/5）に使っていないデータだけで推定したもの",
    "1mm以上と弱い雨の差は検定していない"], 15, GRAY)

# 7. 1日除外
rb = pd.read_csv(RES / "d75" / "robustness.csv")
jk = rb[rb["標本"].str.startswith("除外")]
s = page("特定の雨の日に頼った結果ではない",
         f"雨の日を1日ずつ除いて推定し直した平均の遅れの差（秒）：{jk['係数'].min():.0f}〜{jk['係数'].max():.0f}秒")
bar(s, 0.6, 1.9, 12.1, 4.6, [d[-5:].replace("-", "/") for d in jk["標本"]], list(jk["係数"]), "0")
text(s, 0.7, 6.55, 11.5, 0.4, f"横軸は除いた日。対象は雨の到着が500件以上の18日（雨の{S['rain_share_500']:.1%}）", 14, GRAY)

# 8. 直接比較
dd = pd.read_csv(RES / "d75" / "daily_within_effect.csv")
s = page("注意：直接比べると差は小さい",
         f"同じ日・路線・時間帯どうしの 雨あり−雨なし（秒）：平均 +{dd['diff'].mean():.0f}秒、"
         f"{len(dd)}日中 {(dd['diff'] > 0).sum()}日がプラス")
# 正負が混ざる棒は LibreOffice のグラフだと負が上向きになるため、図形で描く
top, height, left, width = 2.15, 3.55, 0.7, 12.0
vmax, vmin = dd["diff"].max(), dd["diff"].min()
scale = height / (vmax - vmin)
zero = top + vmax * scale
step = width / len(dd)
rect(s, left, zero - 0.01, width, 0.02, GRAY)
for i, (day, v) in enumerate(zip(dd["date"], dd["diff"])):
    x = left + i * step
    rect(s, x + step * 0.18, zero - v * scale if v > 0 else zero, step * 0.64, abs(v) * scale,
         RED if v > 0 else GRAY)
    y = zero - v * scale - 0.3 if v > 0 else zero - v * scale + 0.02
    text(s, x - 0.05, y, step + 0.1, 0.28, f"{v:+.0f}", 13, align=PP_ALIGN.CENTER, gap=0)
    text(s, x - 0.1, 6.22, step + 0.2, 0.28, day[5:].replace("-", "/"), 11, align=PP_ALIGN.CENTER, gap=0)
text(s, 0.7, 6.55, 11.5, 0.4, "回帰の +28秒との差が生じる理由は調べていない", 14, GRAY)

# 9. 限界
s = page("この結果の限界")
text(s, 0.7, 1.6, 12, 5.2, [
    "・比べ方で差の大きさが変わる（回帰 +28秒、直接比較 +5秒）",
    "・雨の影響を担うのは実質18日で、t値はやや楽観的",
    f"・バス停から観測点まで中央値{S['dist_median_km']:.1f}km。バス停の実際の雨とは違うことがある",
    "・降水量は取得時点の直近10分値で、通過時刻と少しずれることがある",
    "・ほとんどが弱い雨。強い雨の影響はよく分からない",
    "・10〜12月の都営バスだけの結果。他の季節や事業者には当てはまるか不明",
    "・雨が原因だとは確認できていない（傾向まで）"], 20, gap=18)

# 10. 終了
s = page("プロジェクトの終了")
text(s, 0.7, 1.6, 12, 2.6, [
    "・2026年12月15日でデータ収集を終了（定期実行2件を停止）",
    "・本報告をもって ID-37 を終了。追加の収集・解析は予定しない",
    "・蓄積した生データは手元に保持し、公開しない"], 22, gap=18)
text(s, 0.7, 4.6, 12, 0.4, "出典", 16, bold=True)
text(s, 0.7, 5.05, 12, 1.6, [
    "公共交通データ：公共交通オープンデータセンター（https://www.odpt.org/）、東京都交通局",
    "　データの正確性・完全性は保証されない。本資料は事業者の公式見解ではない",
    "気象データ：気象庁アメダス（https://www.jma.go.jp/bosai/amedas/）。分析は本プロジェクトで実施"], 14, GRAY)

out = HERE / "id37_report.pptx"
prs.save(out)
# LibreOffice の画面なし実行は、フォントの場所を教えないと日本語が欠ける
with tempfile.TemporaryDirectory() as tmp:
    conf = Path(tmp) / "fonts.conf"
    conf.write_text('<?xml version="1.0"?><fontconfig><dir>/System/Library/Fonts</dir>'
                    '<dir>/Library/Fonts</dir><dir>/System/Library/AssetsV2</dir>'
                    f'<cachedir>{tmp}/cache</cachedir></fontconfig>')
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(HERE), str(out)],
                   check=True, env={**os.environ, "FONTCONFIG_FILE": str(conf)})
