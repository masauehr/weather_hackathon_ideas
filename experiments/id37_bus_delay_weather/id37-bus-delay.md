# ID-37 バス遅延×天気（終了）

都営バスの遅れと雨の関係を調べた検証。**2026-12-15 に終了**（データ収集・解析とも）。
同日、ハッカソン準備全体（`weather_hackathon_ideas`）も一旦終了した。
場所: `weather_hackathon_ideas/experiments/id37_bus_delay_weather/`

## 成果物
- `REPORT.md` — 最終報告（収集方法・解析方法・結果・限界）
- `report/id37_report.pptx`・`report/id37_report.pdf` — 発表資料（10ページ）

## 資料の作り直し
```bash
cd ~/projects/weather_hackathon_ideas/experiments/id37_bus_delay_weather
/opt/homebrew/bin/python3 src/analyze_prelim.py d75 2026-12-14
/opt/homebrew/bin/python3 src/robustness.py
/opt/homebrew/bin/python3 report/make_slides.py
```
生データ（`data/`、約1.2GB、git管理外）が手元にある場合のみ、上の2行目までを再実行できる。

## 残したデータ
`data/`（約1.2GB）は、ディスクの空きが足りなくなったら削除する予定。詳細はバックアップマニュアル（`mac_backup/mac-backup.md`）の「削除予定のデータ」を参照。

## 停止した定期実行
`~/Library/LaunchAgents/com.user.id37_bus_delay.plist.disabled` と
`com.user.id37_publish_stats.plist.disabled`（削除せず改名して無効化）。

## 資料作成で分かったこと
- LibreOffice の画面なし変換は、`FONTCONFIG_FILE` でフォントの場所を指定しないと日本語が欠ける。
- 正負が混ざる棒グラフは、LibreOffice の変換で負の値が上向きになったため、図形で描いた。
