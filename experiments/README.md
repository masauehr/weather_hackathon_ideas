# experiments/ — 検証コード

**[← README（目次）](../README.md)**

アイデアを本設計する前の「相関があるか」を数時間で確かめる小規模スパイク置き場。

## ルール
- 気象データは **気象庁** から取得（[CLAUDE.md](../CLAUDE.md)）。相手側は **公開データのみ**、個人データ不可。
- 生データは `data/`（`.gitignore` 済み）。コミットするのはコードと結果メモ（`README.md`）だけ。
- 実行環境は conda env `met_env`（Python 3.11）。ルートの [requirements.txt](../requirements.txt) 参照。
- 図表には「気象庁ホームページ」等の出典を明記。

## 一覧
| ディレクトリ | 対応アイデア | 内容 | 状態 |
|---|---|---|---|
| [cs07_veg_price/](cs07_veg_price/)（結果まとめ: [SPINACH_FINDINGS.md](cs07_veg_price/SPINACH_FINDINGS.md)） | [ID-25](../docs/idea_catalog.md) / [CS-07](../docs/correlation_studies.md) | 産地の気象 → 数週後の葉物卸売価格 の先行性 | **一部GO（2026-09-02）**。日照のみ=NO-GO → 気象4特徴 → ほうれんそう×真夏日数(前橋) → 15年月次 ρ=+0.34 → **分布ラグ回帰(HAC)で季節・トレンド・AR1・降水を統制しても hot_anom_L1 β=+0.0096, t=+3.3, p=0.001（真夏日+10日→翌月価格+約10%）** → 産地合成(7官署)でも不変、**入荷量の回帰で真夏日→供給減 t=−4.6/−3.2（真夏日+10日→入荷量−15%）＝価格上昇は供給減が経路**。直接被害と作付け判断は月次では分離不能。**月次 Yes/No の早期警戒アラートとしては弱い（トレンド除去後 AUC≈0.55, リフト≈1.0）** — 連続効果は本物だが2値には落ちない。レタスは終了。結果まとめ [SPINACH_FINDINGS.md](cs07_veg_price/SPINACH_FINDINGS.md) |
| [id35_synthetic_typhoon/](id35_synthetic_typhoon/) | [ID-35](../docs/idea_catalog.md) | 気象庁ベストトラック（台風の中心気圧時系列）を条件付きVAEで学習し、「もっと強い台風」の合成データを生成できるか | **一部GO（2026-09-29）**。データ取得・学習・生成・妥当性チェック・Claudeによる平文説明レポートまで一通り機械的に動作。ただし**観測史上最低(870hPa)を大きく下回る条件を指定しても、この単純なCVAE構成では指定通りの強さには外挿できない**（条件が観測範囲から離れるほどズレが拡大）。気圧-風速の物理的整合性は観測範囲内では確認（r≈0.97）。詳細は [README.md](id35_synthetic_typhoon/README.md) |
| [id37_bus_delay_weather/](id37_bus_delay_weather/) | ID-37（新規） | ODPT（公共交通オープンデータ）の都営バスのリアルタイム位置情報＋時刻表から遅延を算出し、アメダス降水量と相関を検証 | **終了（2026-10-02〜12-15、約354万件）**。[最終報告](id37_bus_delay_weather/REPORT.md)。雨の日は平均遅延+28秒の傾向（因果は未確認）。詳細は [README.md](id37_bus_delay_weather/README.md) |
`cs32_chart_vlm/`（ID-32）・`id15_dry_route/`（ID-15）・`id01_curtailment_compare/`（ID-01）はいずれも検証GOのため独立プロジェクトへ切り出し済み（ID-32・ID-15は2026-09-29、ID-01は2026-10-02）で、本ディレクトリにはコードが残っていません。検証内容・実装先は [README.mdの「実装した案」](../README.md#-実装した案設計--実装まで進んだもの)を参照。
