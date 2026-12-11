# USGS MCS country production and reserves / USGS MCS 国家产量与储量

**DOI: pending Zenodo registration / 待 Zenodo 登记。** No repository, release or DOI has been created by this delivery.

## English

Machine-readable copies of USGS-authored statistics already displayed on
[MetalsGoWhere country pages](https://metalsgowhere.com/atlas/en/copper/by-country/).
The current input is **Mineral Commodity Summaries 2026, February edition**:
2024 and 2025e production, and reserve stocks reported in that edition.
This is an edition snapshot, not a complete historical series.

The initial files are generated from the committed public sidecars in
`yangodds/metals-gateway` at baseline `1cc9659c`, using `tools/open_dataset/generate.py`.
These are the same inputs as the public by-country renderer, not a scrape of
project or member data. `data/usgs-mcs-metadata.json` records exact input hashes,
chapter URLs, source table notes and the transcription check date.

| Files under `data/` (CSV and JSON) | Scope |
| --- | --- |
| `usgs-mcs-country-production` | Eight metals: copper, nickel, aluminium, zinc, lead, tin, lithium, iron ore. Mine, refinery, smelter, usable ore and contained iron remain separate bases. |
| `usgs-mcs-country-reserves` | Seven metals; aluminium has no reserve column. Iron ore crude-ore reserves and iron content remain separate. |
| `usgs-mcs-country-capacity` | Aluminium yearend smelter capacity, not output. |
| `usgs-mcs-supply-watch-denominators` | Only the world reference-year mine production displayed in Supply Watch: copper, nickel, cobalt, zinc, tin, lithium. Not a complete cobalt country table. |

World totals and “Other countries” are explicitly typed; they must not be added
to the individually listed countries. Geographic names follow USGS, including
territories. Rounded world totals need not equal the sum of rows. Lithium world
production excludes the United States. Preserve all notes when reusing numbers.

### Fields

Both formats have the same fields and row order. CSV uses UTF-8, LF, a header,
lowercase booleans, and blank cells for JSON nulls. All numeric quantities retain
the source scale: **copper/zinc/lead/aluminium use thousand metric tons; nickel,
tin and lithium use metric tons. Iron ore production uses thousand metric tons,
but reserves use million metric tons.** Never combine different bases or units.

| Field | Meaning |
| --- | --- |
| `metal` | Stable commodity slug (`aluminium`, `iron-ore`, etc.). |
| `country` | USGS label; `World` for a rounded world total. |
| `year` | Production/capacity calendar year; null for reserve stocks (use edition). |
| `quantity` | Source-scale number; null for withheld/unavailable/missing values. A numeric lower bound is qualified below. |
| `unit` | Scale and material; no implicit tonnes conversion. |
| `basis` | `mine`, `refinery`, `smelter`, `usable_ore`, `contained_iron`, `reserves`, `reserves_crude_ore`, `reserves_contained_iron`, `yearend_smelter_capacity`. |
| `estimated` | Explicit `e` column or source estimate note. False means no explicit `e`, not guaranteed exactness. |
| `usgs_table` | Locator: source ID, commodity, exact sidecar column (e.g. `usgs-mcs2026:copper:mine_2025e`). |
| `usgs_url` | Original USGS chapter PDF. |
| `mcs_edition` | Edition month (`2026-02`), distinct from observation year. |
| `raw_quantity` | Original cell text (world totals use the stored number). |
| `qualifier` | `value`, `greater_than`, `withheld` (W), `not_available` (NA), `missing` (dash/blank), or `none_reported`. |
| `row_type` | `country_or_territory`, `aggregate` or `world`. |
| `notes` | All table footnotes retained with each row; joined with ` | `. |

`data/usgs-mcs-manifest.json` records the SHA-256, byte size and row count of
each file except itself. It contains no changing download timestamp.

### Sources and rights

Source chapters: [copper](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-copper.pdf),
[nickel](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-nickel.pdf),
[aluminum](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-aluminum.pdf),
[zinc](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-zinc.pdf),
[lead](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-lead.pdf),
[tin](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-tin.pdf),
[lithium](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-lithium.pdf),
[iron ore](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-iron-ore.pdf),
[cobalt](https://pubs.usgs.gov/periodicals/mcs2026/mcs2026-cobalt.pdf).
The last supplies only the public world denominator, not a country series.

USGS-authored data are in the U.S. public domain; see
[USGS copyrights and credits](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits)
and [USGS reports policy](https://www.usgs.gov/media/audio/are-usgs-reports-copyrighted).
Separately credited third-party content has its own rights. No report images,
logos, third-party price series, company/project figures, exchange data or
private material are included. The dataset compilation and documentation are
[CC BY 4.0](LICENSE). This does not impose new restrictions on public-domain facts
or relicense linked third-party documents. Attribute MetalsGoWhere, credit USGS,
retain source/qualification/license links, and indicate changes to the compilation.

### Updates and verification

Substantive updates follow each annual USGS edition and later corrections.
The upstream USGS transcription is reviewed in metals-gateway under
`docs/RUNBOOK_USGS_MCS_2027.md`; this updater never invents a new edition or
parses PDFs. The Monday **03:29 UTC** workflow checks the fixed public JSON
downloads on `https://metalsgowhere.com/data/`, validates them and regenerates CSV.
These new endpoints must be installed by the website operator first; they are
prepared in the accompanying patch and are not claimed live by this delivery.

Python 3.10+ and the standard library are sufficient:

```sh
python3 -m unittest discover -s tests -v
python3 scripts/update.py
```

The boundary assertion rejects every nested project/company field, including
camelCase and Chinese spellings. Unknown row fields, other commodity/source
URLs, invalid numbers, duplicate observations, redirects, non-JSON responses,
inconsistent hashes and partial downloads abort before any output is written.
It fails instead of silently stripping prohibited fields. All JSON is canonical;
CSV is deterministically generated from that JSON. Unchanged checks write
nothing and create no commit, tag or Release. Changed data produces one commit,
a `vYYYY.MM.DD.<run-number>` tag and GitHub Release. Zenodo archiving belongs to
the repository integration switch; the workflow makes no Zenodo API calls.
If a Release fails after the commit/push, inspect Actions and recover it manually;
an unchanged rerun does not recreate a missing Release. No workflow is run here.

### Citation

> MetalsGoWhere. *USGS MCS country production and reserves*. Selected release/version.
> CC BY 4.0. DOI: [pending Zenodo registration]. Underlying statistics: U.S. Geological Survey,
> *Mineral Commodity Summaries*, cited chapter, edition, year, unit and qualifications.

See `CITATION.cff` and `.zenodo.json`. A real DOI must replace the placeholder
after repository registration; no existing Atlas or copper-sample DOI is reused.

## 中文

本数据集把 [MetalsGoWhere 分国家页面](https://metalsgowhere.com/atlas/copper/by-country/)
已公开展示的 USGS 编制统计整理成 CSV 和 JSON。当前输入为 **USGS《矿产品概要》2026 年
2 月版**，含 2024 年及 2025 年估计产量，以及该版报告的储量；不是完整历史时间序列。
初始数据由 metals-gateway 基线 `1cc9659c` 中的公开 sidecar 生成，与分国家页面使用
同一份输入，不读取会员资料、公司披露或项目数据。元数据文件记录输入 SHA-256、
原章链接、脚注和核对日期。

文件范围与上表一致：八种金属的产量、七种金属的储量、单列的原铝年末冶炼产能，
以及供给扰动页已经展示的六种金属世界产量分母（含钴，但不构成钴分国家表）。
`World` 为世界总量，`Other countries` 为合计项，均不得与各国行重复相加。
世界总量经过四舍五入；锂的世界产量不含美国。地名按 USGS 原文保留，含地区。

| 字段 | 含义 |
| --- | --- |
| metal / country | 金属代码 / USGS 国家或地区原名，World 为世界。 |
| year / mcs_edition | 产量或产能所属年 / USGS 版次月份；储量不是年度流量，year 留空。 |
| quantity / unit / basis | 原尺度数值 / 数量级与物料 / 矿山、精炼、冶炼、可用矿石、含铁量、储量或年末产能口径。 |
| estimated | 来源明确标注估计时为 true；false 不表示精确无误。 |
| usgs_table / usgs_url | 原表列定位符 / USGS 原章 PDF 链接。 |
| raw_quantity / qualifier | 原始单元格 / 数值、下限、保密 W、不可得 NA、缺失或未报告限定。 |
| row_type / notes | 国家地区、合计或世界 / 原表脚注。 |

**铜、锌、铅、铝用千吨；镍、锡、锂用吨；铁矿石产量用千吨、储量用百万吨。**
不跨单位或口径相加，不把年末产能当作产量。`>9,100,000` 保留大于号及下限标记；
W、NA、破折号和空白保持缺失，不能填零。JSON null 在 CSV 中为空，布尔值为小写，
两格式字段和行序一致。清单文件记录字节数、行数与 SHA-256，不因重复检查更新时间。

来源章节与使用条件见英文区的逐项链接。USGS 编制的统计属美国公共领域，
另行署名的第三方材料不在此范围。本汇编及文档采用 **CC BY 4.0**；这不对公共领域
事实增加限制，也不重新授权原文、图片或第三方材料。引用请署名 MetalsGoWhere、
注明 USGS，并保留期间、版次、单位、脚注、许可链接及修改说明。
公司、项目、交易所、价格及私有材料均不收录，公开铜项目样本也不在本数据集中。

每年 USGS 新版及后续更正后更新；上游按既有换版手册核对后生成。
Workflow 每周一 UTC 03:29 检查固定的公开 JSON，无变化不写文件、不提交、不打标签、
不发 Release；有变化才执行这些步骤。更新器只用 Python 标准库，递归拒绝任何
project、company、项目或公司字段，遇到异常整次失败，在写入前停止，不删字段放行。
网站下载地址须先由获准的运营流程安装本单补丁，本单没有发布或声称地址已上线。
安装后运行命令见英文区；Zenodo 由仓库开关接管，需登记后填入真实 DOI。

引用方式：MetalsGoWhere，《USGS MCS 国家产量与储量》，所选版本，CC BY 4.0，
DOI：[待 Zenodo 登记]。另注明 USGS《矿产品概要》的对应章节、版次、年份、单位和限定。
