"""Build PPTX/PDF/HTML research deliverables from saved, checked numerical runs.
Requires tools/presentation-requirements.txt in addition to project requirements.
"""
import argparse, hashlib, html, io, json, shutil, subprocess, urllib.request, zipfile
from pathlib import Path
import numpy as np
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont as FontToolsFont

ROOT=Path(__file__).resolve().parents[1]
BASE='https://dzhanibekov.nex11.me/'
SOURCES=[
 ('S1','IYPT 2026 官方題目，第 7 題','https://www.iypt.org/wp-content/uploads/2025/07/Problems-for-IYPT-2026-3.pdf'),
 ('S2','David Tong, Classical Dynamics, §3.3–3.4','https://www.damtp.cam.ac.uk/user/tong/dynamics/dynhtml/S3.html'),
 ('S3','Van Damme, Mardešić & Sugny (2016), The tennis racket effect in a three-dimensional rigid body','https://arxiv.org/abs/1606.08237'),
 ('S4','Peterson & Schwalm (2021), Euler’s rigid rotators…; AJP 89, 349–357','https://doi.org/10.1119/10.0003372')]

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study',type=Path,required=True);p.add_argument('--scaling',type=Path,required=True);p.add_argument('--output',type=Path,default=ROOT/'3d-model/research');args=p.parse_args()
 args.study=args.study.resolve();args.scaling=args.scaling.resolve();args.output=args.output.resolve()
 out=args.output;out.mkdir(parents=True,exist_ok=True);assets=out/'figures';assets.mkdir(exist_ok=True)
 s=json.loads((args.study/'summary.json').read_text());sc=json.loads((args.scaling/'summary.json').read_text());b=s['baseline'];fits=sc['fits']
 def fmt(x,n=5):return f'{x:.{n}g}'
 for src in [args.study,args.scaling]:
  for f in src.glob('*.png'):shutil.copy2(f,assets/f.name)
 # Bundle pinned upstream distributions and local source into a single offline HTML.
 page=(ROOT/'3d-model/index.html').read_text();vendor={}
 for url in ['https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js','https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js']:
  data=urllib.request.urlopen(url,timeout=45).read();vendor[url]=hashlib.sha256(data).hexdigest()
  page=page.replace(f'<script src="{url}"></script>','<script>\n'+data.decode().replace('</script','<\\/script')+'\n</script>')
 css=(ROOT/'3d-model/simulator-v2.css').read_text();page=page.replace('<link rel="stylesheet" href="./simulator-v2.css" />','<style>'+css+'</style>')
 for name in ['physics-core.js','research-controls.js','simulator-v2.js']:
  page=page.replace(f'<script src="./{name}"></script>','<script>\n'+(ROOT/'3d-model'/name).read_text().replace('</script','<\\/script')+'\n</script>')
 page=page.replace('href="./research/"',f'href="{BASE}research/"')
 (out/'simulator.html').write_text('<!-- Offline bundle: Three.js r128 MIT; local physics sources in research-data.zip. -->\n'+page)
 shutil.copy2(args.study/'baseline/config.json',out/'baseline-config.json')
 # One archive retains the actual inputs, raw trajectories, and source snapshot.
 with zipfile.ZipFile(out/'research-data.zip','w',zipfile.ZIP_DEFLATED) as z:
  for prefix,src in [('complete-study',args.study),('scaling-study',args.scaling)]:
   for f in sorted(src.rglob('*')):
    if f.is_file():z.write(f,Path(prefix)/f.relative_to(src))
  for group in ['simulation','tests','theory','experiment','tools']:
   for f in sorted((ROOT/group).rglob('*')):
    if f.is_file() and f.suffix in ['.py','.js','.md','.txt'] and 'output' not in f.parts and '__pycache__' not in f.parts:z.write(f,Path('source')/f.relative_to(ROOT))
  for f in ['requirements.txt','docs/simulation_research_v2.md']:z.write(ROOT/f,Path('source')/f)
  z.writestr('README.txt','NUMERICAL SIMULATION ONLY. No physical experiment dataset.\nEach case: config.json, timeseries.csv (SI), events.json, provenance.json.\nSource snapshot includes uncommitted research additions; provenance dirty=true is disclosed.\nReproduce: python simulation/scaling_study.py; python simulation/complete_study.py --output NEW_DIRECTORY.\nUse event thresholds 15,45,135,170 degrees.\n')
 slides=[]
 def add(title,bullets,kicker='研究結果',figure=None,notes='',links=None):slides.append(dict(title=title,bullets=bullets,kicker=kicker,figure=figure,notes=notes,links=links or []))
 add('中間軸為何翻轉？',['IYPT 2026｜第 7 題 Tennis racket theorem','Euler 方程、姿態事件、參數尺度與自由落體觀察窗','理論與數值研究完整版｜2026-10-28','證據範圍：數值模擬；尚無實體實驗量測'], 'DZHANIBEKOV / TENNIS RACKET',notes='本簡報回答專案既定六題。所有圖表由本次實際執行產生，沒有生成或代填實體實驗數據。可使用後段附件下載模擬器與重現資料。')
 add('先看研究得到什麼',['最小與最大慣量軸：小擾動有界；中間軸：存在指數成長模態。','相同慣量及相對初態下，翻轉時間與 |Ω| 成反比。','小擾動主要延長等待時間；翻轉持續時間較不敏感。','飛行窗太短時，失穩存在仍可能看不到完整翻轉。'],notes='以上結論限定無外力矩剛體模型及本研究測試範圍。不能以數值吻合代替實驗驗證。')
 add('題目與六個研究問題',['RQ1：三個主軸的穩定性為何不同？','RQ2–3：慣量、轉速與初始擾動如何決定失穩時間？','RQ4–5：角速度變號等於翻轉嗎？初態有哪些運動類型？','RQ6：拋出到落地的時間是否足以觀察翻轉？'],'研究設計｜S1',notes='官方題目要求研究自由落體期間相關參數如何影響轉動。我們以質心旋轉與拋體平移解耦的理想模型建立可量化問題，而非只展示動畫。')
 add('證據層級與完成範圍',['理論：Euler 方程、線性穩定性、守恆量與尺度推導。','數值：完整非線性積分、參數掃描、擬合與收斂檢查。','實驗：已提出可執行量測方案；尚未取得獨立資料。','結果可支持模型內一致性，尚不能量化真實物體的模型誤差。'],'方法與邊界',notes='沒有實體試驗檔案；任何實驗平均值、標準差、實測 R² 或理論實驗百分比誤差皆不填造。')
 add('模型、單位與座標',['剛體、均勻重力、忽略空氣力矩；以質心為原點。','body frame 為主軸；I₁ ≤ I₂ ≤ I₃，且 I₃ ≤ I₁ + I₂。','慣量 kg·m²；角速度 rad/s；時間 s；g = 9.80665 m/s²。','q = [w,x,y,z] 將 body frame 轉到 world frame。'],'理論｜S2',notes='慣量三角不等式是可實現剛體的限制；不能任意挑選三個正數。基準慣量 1,2,2.5 kg m² 是抽象模型，不是手機量測。所有慣量同乘常數不改變無力矩角速度方程。')
 add('Euler 方程與守恆量',['I₁ dω₁/dt = (I₂ − I₃) ω₂ω₃','I₂ dω₂/dt = (I₃ − I₁) ω₃ω₁','I₃ dω₃/dt = (I₁ − I₂) ω₁ω₂','E = ½ Σ Iᵢωᵢ²；Lworld = R(q) Iω = 常向量。'],'理論｜S2',notes='三式是質心主軸座標下的無外力矩方程。角動量在 world frame 固定，body 分量則變動，因此物體改變姿態並不違反角動量守恆。')
 add('RQ1｜中間軸是鞍點',['令 ω ≈ (δ₁, Ω, δ₃)，只保留一階項。','dδ₁/dt = −[(I₃−I₂)/I₁] Ω δ₃','dδ₃/dt = −[(I₂−I₁)/I₃] Ω δ₁','因此 δ₁″ = λ²δ₁；λ = |Ω|√[(I₂−I₁)(I₃−I₂)/(I₁I₃)]。'],'理論推導｜S2',notes='正負實特徵值分別對應成長與衰減模態。精確無擾動純中間軸仍是解；不穩定表示鄰近解會偏離，並非無擾動時自發翻轉。')
 add('RQ1｜兩端軸有界，中間軸放大',['同一慣量 (1,2,2.5) kg·m²；Ω = 10 rad/s；ε = 0.001。','橫向角速度大小除以 |Ω|，用對數尺度比較。','最小與最大軸是振盪；中間軸出現快速放大。'],'數值模擬', 'axis_stability.png',notes='觀察時間 5 s。線性穩定為中性有界而非耗散後回到平衡。橫向分量大小不完全等同姿態翻轉事件。')
 add('RQ2｜慣量比例控制成長率',['κ = λ/|Ω|；固定 I₁、I₃ 時，λ² 對 I₂ 為拋物線。','理論峰值 I₂ = (I₁+I₃)/2，仍須滿足慣量可實現條件。','本次掃描 I₂ = 1.51–2.49 kg·m²，共 15 點。',f'非線性小擾動擬合與理論最大相對差：{fmt(s["max_inertia_growth_relative_error"])}。'],'數值模擬＋理論', 'inertia_study.png',notes='固定 I1=1、I3=2.5、Omega=10，epsilon=1e-6。擬合只取首次 onset 前、相對橫向幅度 2e-6 至 2e-4。後續翻轉可能再經過相同幅度，不能混入初始成長擬合。170度時間不一定在 lambda 峰值達最小，因為觀測門檻與非線性過程亦有影響。')
 add('RQ2｜轉速改變時間尺度',['Euler 方程對角速度為二次齊次；τ = |Ω|t。','固定慣量、ε、方向與 q₀，Ω = 5、10、20、40 rad/s。',f'|Ω|t₁₇₀ 的相對散布 = {fmt(sc["speed_relative_spread"])}。','此為模型尺度驗證，並非實體實驗吻合度。'],'數值模擬', 'speed_scaling.png',notes='縮放輸出間距及觀察期限以比較相同無因次時間。負自旋也需同步改變成長模態方向；原有測試涵蓋負自旋與座標旋轉。')
 add('RQ4｜先定義可觀察的翻轉',['a(t) = s [R(q)e₂] · unit(Lworld(0))，s 使初始 a ≥ 0。','θ(t) = arccos a(t)，相對初始守恆角動量方向。','onset：首次 15°；快速翻轉：45° 到 135°。','完整反轉：首次 170°；計數另外要求起始端遲滯。'],'觀測量定義 v2',notes='這裡不是相對初始 body axis 的純姿態差角，也不是剛體自轉相位。負自旋以 s 修正，q 和 -q 表示同一姿態。零角動量時方向未定義；未達門檻為觀察窗內未見，不是永不翻轉。')
 add('RQ4｜角速度變號與完整反轉不同',[f'基準：ω₂ = 0 於 {b["omega_zero_s"]:.6f} s。',f'15° onset = {b["onset_s"]:.6f} s；170° = {b["full_s"]:.6f} s。',f'45°–135°快速翻轉持續 {b["rapid_s"]:.6f} s。','ω₂ 變號在本定義下對應 90°，仍不是 170°完整反轉。'],'數值模擬', 'observable_definition.png',notes='因 a 與 sign修正後的 I2 omega2/|L| 等價，對本定義 omega2=0 對應90度；時間插值離散誤差仍存在。不同研究若採 Euler 角或相對初始姿態的180度事件，不可直接混用。')
 add('RQ3｜等待時間的對數律',['成長模態 u(t) ≈ u₀ exp(λt)。','固定小角度門檻：t_on ≈ λ⁻¹ ln(1/ε) + B。',f'基準理論斜率 1/λ = {fits[0]["theory_slope"]:.9f} s。','B 取決於門檻與擾動方向；不視為普適常數。'],'理論與研究假說',notes='線性式只描述小擾動初始段。快速翻轉已是非線性過程，不能把指數解延伸到整個180度運動。')
 add('RQ3｜小擾動延後翻轉開始',['ε = 10⁻⁵–10⁻²，每個方向各 7 點。',f'成長方向斜率 {fits[0]["slope"]:.9f} s；相對差 {fits[0]["relative_slope_error"]:.3g}。',f'axis1 方向斜率 {fits[1]["slope"]:.9f} s；相對差 {fits[1]["relative_slope_error"]:.3g}。','快速翻轉時間較穩定；方向改變等待時間截距。'],'數值模擬', 'perturbation_scaling.png',notes='回歸為 onset 對 ln(1/epsilon) 的無權重最小平方法。小擾動子區間使用最小四個 epsilon。所有逐點殘差在 summary.json，不以高R²當作實驗證據。')
 add('RQ5｜用守恆量分類軌道',['D = 2EI₂ − L² = Σ Iᵢ(I₂−Iᵢ)ωᵢ²。','D > 0：最小慣量軸一側；D < 0：最大慣量軸一側。','D = 0：分離軌道，含中間軸鞍點與其連接軌道。','近 D = 0 時等待可很長；有限觀察窗須標為未觀察到。'],'理論｜S2',notes='D 的單位為 kg² m⁴ s⁻²。這是等能量與等角動量曲面的分支分類，不意味所有分支都達170度；170度條件另由初始能量與角動量及軸方向決定。')
 add('RQ5｜方向相同幅度，時序仍不同',['固定 ε = 0.01；φ 每 30° 掃描，共 12 組。','左：ω₁–ω₃ 投影；右：首次 170° 時間，顏色依 D。','初態在成長模態的投影不同，造成不同延遲。','成長方向基準 D ≈ 0，不能推廣為所有初態的週期性。'],'數值模擬', 'phase_study.png',notes='phi 在 body e1-e3 平面由 e1 向 e3 增加。ω0=Omega*(epsilon cos phi,1,epsilon sin phi)。精確成長方向滿足 D=0，理想分離軌道會漸近另一鞍點；數值捨入造成的離開不能當成物理重複週期。')
 add('RQ6｜重力給的是有限觀察窗',['均勻重力對質心淨力矩為零；平移與旋轉近似解耦。','同高度拋回：T_flight = 2v₀y/g。','落地前完整反轉的理想條件：T_flight ≥ t₁₇₀。','實際空氣力矩、形變與非理想釋放可能改變旋轉。'],'理論｜S2',notes='不能將重力直接加入 Euler 角速度方程作為翻轉驅動。若有質心偏移、非均勻場或接觸，模型另論。本條件使用實際鉛直速度，不是總速率。')
 add('RQ6｜基準翻轉需要多長飛行窗？',[f'基準 t₁₇₀ = {b["full_s"]:.6f} s。',f'同高度臨界鉛直速度 v₀y ≈ {s["critical_v0_m_s"]:.4f} m/s。',f'對應質心上升高度約 {s["critical_height_m"]:.4f} m。','此為模型計算；非實測拋擲，亦非建議照此高度操作。'],'數值模擬＋理想拋體', 'free_fall.png',notes='高度由 vcrit²/(2g) 計算。可用更高角速度縮短時間，或設計更可觀測的門檻與拍攝；是否安全與實際可行仍需低能量試驗評估。')
 add('數值方法：兩個獨立實作',['Python：DOP853，rtol = 10⁻¹⁰、atol = 10⁻¹²。','瀏覽器：RK4，固定 h = 1/1440 s；步後四元數正規化。','基準輸出間距 0.001 s；門檻時間局部線性插值。','逐案例保存設定、時間序列、事件、版本與依賴。'],'可重現性',notes='小誤差是本次範圍的檢查結果，不保證任意轉速、時間和步長皆如此。四元數投影不能單獨保證能量或角動量守恆；必須分別監測。資料包保留來源快照，揭露新增腳本執行時 dirty=true。')
 conv=sc['convergence'][0]['full_times'];maxres=max(abs(x) for f in fits for x in f['residuals'])
 add('誤差、收斂與擬合殘差',[f'新研究最大全程能量相對差 {s["max_energy_error"]:.3g}。',f'world 角動量向量相對差 {s["max_L_error"]:.3g}；q 範數差 {s["max_qnorm_error"]:.3g}。',f'輸出 Δt 從 0.004 到 0.0005 s：t₁₇₀ 差 {abs(conv[0]-conv[-1]):.3g} s。',f'對數擬合最大絕對殘差 {maxres:.3g} s。'],'數值驗證', 'numerical_error.png',notes='右圖另外呈現30秒近分離軌道守恆監測，和左側輸出取樣收斂不同。加嚴積分容差與縮短輸出間距分別檢查，不能把取樣插值誤差誤認為動力學誤差。')
 thresholds=[]
 for i in range(3):thresholds.append(json.loads((args.scaling/f'threshold-{i}/events.json').read_text()))
 add('門檻敏感度與未觀察事件',[f'完整門檻 165° / 170° / 175°：{thresholds[0]["full_flip_time"]:.4f} / {thresholds[1]["full_flip_time"]:.4f} / {thresholds[2]["full_flip_time"]:.4f} s。','門檻改變會改變事件時間，必須隨結果一起報告。','0.05 s 短觀察窗：沒有觀察到完整反轉。','資料以 null 記錄缺失事件，不以 0 或外推時間取代。'],'研究判讀',notes='三組門檻為 [10,40,140,165]、[15,45,135,170]、[20,50,130,175] 度。缺失事件屬右設限，不能在回歸時任意當零值或解讀為永不翻轉。')
 add('哪些驗證已完成？',['13 項 Python 測試：守恆、姿態、自由落體、解析解與跨語言。','4 項 JavaScript 測試：參數、輸入、成長方向與時間游標。','瀏覽器：參數套用、事件跳轉、回放、匯出匯入及手機版。','交付另檢查離線 HTML、簡報附件與公開下載。'],'軟體與資料品質',notes='軟體測試通過只代表檢查案例符合模型與介面預期；不代表已完成實體實驗。完整驗證紀錄可參閱公開 delivery-validation.json。')
 add('實體實驗方案：從可辨識事件開始',['使用規則盒體與高對比三軸標記；先做低能量試拍。','兩台同步相機或有尺度標定的多視角，追蹤獨立姿態。','量測質量、尺寸、配重位置；估計慣量與不確定度。','記錄釋放時刻、ω₀、q₀、時間戳、飛行高度與每次失敗。'],'尚未執行的實驗方案',notes='單一相機僅在特定幾何與視角下可恢復三維姿態，不能默認2D追蹤可得完整姿態。IMU須檢查量程、取樣率、漂移與機身軸轉換。由模型積分出的姿態不能當獨立影片量測。')
 add('如何把實驗做成可比較資料？',['第一階段：少量試拍確認標記、遮蔽與時間解析度。','第二階段：控制慣量、主軸、轉速；每條件預定至少 5 次。','將實測初態輸入模型，按相同角度門檻比較事件。','完整保存未達門檻、遮蔽與失敗案例；不只挑成功片段。'],'實驗設計提案',notes='至少5次是起始規劃而非統計充分性的保證；試拍後再按離散程度決定樣本數。角動量方向可用獨立姿態導出的角速度與已量測慣量估計，須將導數噪聲與初態估計誤差納入。')
 add('不確定度與非理想效應',['時間解析度：幀間距、同步、釋放判定與角度插值。','初態：Ω、ε、方向與 q₀ 的估計誤差；小 ε 尤其敏感。','參數：質量分布與主軸估計；均勻盒體只是近似。','模型：空氣力矩、形變、碰觸與 IMU 飽和須由殘差判斷。'],'實驗分析提案',notes='不能預填實驗誤差百分比。可由重抽樣影片標記和慣量參數的 Monte Carlo 傳播，報告事件時間區間。未觀察到事件另做設限分析，而非強行套用常態平均。')
 add('研究限制與可反駁條件',['本研究忽略外力矩；尚無獨立實體量測。','線性 λ 僅適用小擾動，不能描述整次翻轉。','170° 是操作定義，不等於所有文獻的 180°幾何翻轉。','若實測控制初態後仍系統性偏離，需檢查慣量與非理想力矩。'],'證據邊界｜S3、S4',notes='S3研究一整圈中間軸旋轉對應的幾何扭轉，S4使用橢圓函數描述完整剛體解；本研究不宣稱重現其所有結果。未以 Jacobi 橢圓函數作全非對稱解析驗證，現有解析測試為純主軸及對稱陀螺。')
 add('六個問題的回答',['RQ1：中間軸有實特徵值；兩端軸線性振盪。','RQ2–3：λ = |Ω|κ；等待時間隨 ln(1/ε) 成長。','RQ4–5：變號是 90°診斷；姿態事件與軌道分支需分開定義。','RQ6：均勻重力不驅動質心自轉，飛行窗決定是否看得見。'],'研究結論',notes='以上為理論與數值結論；完整實證研究仍須完成實體資料取得。最具體的新成果是以同一事件定義串接 Python、瀏覽器、參數掃描及未來影片量測。')
 add('現場演示｜重現基準案例',['開啟網站或附件 simulator.html；可完全離線操作。','載入 baseline-config.json，確認慣量 1 / 2 / 2.5 kg·m²。','Ω = 10 rad/s、ε = 0.01、成長方向、觀察 3 s。','跳至 15° / 170°事件，拖曳時間軸，再匯出 CSV 與 JSON。'],'模擬器與操作',links=[('開啟線上模擬器',BASE),('下載單檔離線 HTML',BASE+'research/simulator.html'),('下載基準設定',BASE+'research/baseline-config.json')],notes='PDF的HTML連結開啟公開HTML，可另存新檔。PowerPoint下一頁另嵌入HTML附件；若軟體不支援OLE，仍可透過下載連結取得相同檔案。')
 add('附件｜HTML、網站與原始資料',['嵌入附件：simulator.html（PowerPoint 桌面版支援時可開啟）。','單檔 HTML 已內含 Three.js r128、控制器、樣式與物理核心。','research-data.zip：逐案例原始資料、設定、事件與程式快照。','完整交付包另含 PPTX、PDF、網頁簡報、HTML 與研究報告。'],'可攜式交付',links=[('網站與所有下載',BASE+'research/'),('HTML 模擬器',BASE+'research/simulator.html'),('研究原始資料 ZIP',BASE+'research/research-data.zip')],notes='PDF不能內嵌可直接操作的JavaScript模擬器；以可點擊連結與同附HTML交付。PowerPoint以OLE Package保留原始HTML bytes，部分系統會基於政策停用OLE，使用ZIP內HTML即可。')
 add('重現研究與版本追溯',['安裝 requirements.txt 與 tools/presentation-requirements.txt。','執行 scaling_study.py 與 complete_study.py 到新目錄。','每例 provenance 記錄引擎 revision、dirty、依賴與誤差。','資料包附本次程式快照；manifest.json 記錄所有交付檔雜湊。'],'可重現性',notes='執行命令詳見 research-report.md。新增腳本在數值執行時尚未提交，故dirty=true；不能只用引擎revision重建本次研究，必須搭配資料包內的source快照。')
 add('資料與理論來源',[f'{tag}｜{name}' for tag,name,url in SOURCES],'參考文獻',links=[(tag+' 原始來源',url) for tag,name,url in SOURCES],notes='來源查核日2026-10-28。本簡報自行推導與重新計算數值圖表，未將文獻圖表當成本研究測量。文獻用於題目與模型背景，研究量值來自本次原始資料。')
 # Shared deck source ensures each format contains the same claims.
 (out/'slides.json').write_text(json.dumps(slides,ensure_ascii=False,indent=2)+'\n')
 prs=Presentation();prs.slide_width=Inches(13.3333);prs.slide_height=Inches(7.5)
 pdfmetrics.registerFont(TTFont('Chinese','/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'))
 pdfmetrics.registerFont(TTFont('Math','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
 chinese_cmap=FontToolsFont('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',fontNumber=0).getBestCmap()
 def runs(value):
  parts=[]
  for ch in value:
   font='Chinese' if ord(ch) in chinese_cmap else 'Math'
   if parts and parts[-1][0]==font:parts[-1]=(font,parts[-1][1]+ch)
   else:parts.append((font,ch))
  return parts
 def stringwidth(value,size):return sum(pdfmetrics.stringWidth(t,font,size) for font,t in runs(value))
 pdf=canvas.Canvas(str(out/'research-presentation.pdf'),pagesize=(960,540));pdf.setTitle('中間軸為何翻轉？理論與數值研究')
 navy='102B46';teal='007F88';muted='52677A'
 def text(slide,x,y,w,h,value,size,color=navy,bold=False):
  box=slide.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h));tf=box.text_frame;tf.word_wrap=True;tf.margin_left=0;tf.margin_top=0
  for j,line in enumerate(value.split('\n')):
   par=tf.paragraphs[0] if j==0 else tf.add_paragraph()
   for font,content in runs(line):
    run=par.add_run();run.text=content;run.font.name='WenQuanYi Zen Hei' if font=='Chinese' else 'DejaVu Sans';run.font.size=Pt(size);run.font.bold=bold;run.font.color.rgb=RGBColor.from_string(color)
  return box
 def pdftext(x,y,value,size=18,color=navy):
  pdf.setFillColor('#'+color)
  for font,content in runs(value):
   pdf.setFont(font,size);pdf.drawString(x,540-y-size,content);x+=pdfmetrics.stringWidth(content,font,size)
 icon=Image.new('RGB',(180,90),'#007f88');ImageDraw.Draw(icon).text((30,30),'HTML  /  3D',fill='white');icon.save(out/'html-attachment.png')
 for i,d in enumerate(slides):
  slide=prs.slides.add_slide(prs.slide_layouts[6]);slide.background.fill.solid();slide.background.fill.fore_color.rgb=RGBColor(247,250,252)
  pdf.setFillColor('#f7fafc');pdf.rect(0,0,960,540,fill=1,stroke=0)
  text(slide,.65,.35,12,.3,d['kicker'],12,teal,True);pdftext(47,25,d['kicker'],12,teal)
  text(slide,.65,.88,12,1,d['title'],30,bold=True);pdftext(47,65,d['title'],29)
  hasfig=bool(d['figure']); top=1.85
  if hasfig:
   # Figure on left; concise, wrapped findings on right.
   imagepath=assets/d['figure'];im=Image.open(imagepath);iw,ih=im.size
   scale=min(8.2/iw,4.6/ih);ww,hh=iw*scale,ih*scale
   slide.shapes.add_picture(str(imagepath),Inches(.55),Inches(top),width=Inches(ww),height=Inches(hh))
   pdf.drawImage(ImageReader(str(imagepath)),40,540-top*72-hh*72,width=ww*72,height=hh*72)
   bx,bw,fs=9.0,3.6,16
  else:bx,bw,fs=.8,11.7,22
  cy=top
  import textwrap
  for bullet in d['bullets']:
   # CJK width is close to font size, unlike Latin character width.
   units=sum(1 if ord(c)>255 else .53 for c in bullet);lines=max(1,int(np.ceil(units/(bw*72/fs))))
   height=lines*fs*1.32/72+.18
   text(slide,bx,cy,bw,height,'• '+bullet,fs)
   # Wrap PDF by measured glyph widths.
   line=''; py=cy*72
   for ch in '• '+bullet:
    if stringwidth(line+ch,fs)>bw*72:
     pdftext(bx*72,py,line,fs);py+=fs*1.32;line=''
    line+=ch
   if line:pdftext(bx*72,py,line,fs)
   cy+=height
  if d['links']:
   ly=5.6 if not hasfig else 6.5
   for label,url in d['links']:
    box=text(slide,.8,ly,11,.24,label+' ↗',12,teal)
    box.text_frame.paragraphs[0].runs[0].hyperlink.address=url
    pdftext(58,ly*72,label+'  '+url,10,teal);pdf.linkURL(url,(58,540-ly*72-15,920,540-ly*72),relative=0)
    ly+=.26
  if i==28:
   slide.shapes.add_ole_object(str(out/'simulator.html'),'Package',Inches(10.7),Inches(5.55),width=Inches(1.5),height=Inches(.75),icon_file=str(out/'html-attachment.png'))
  foot=f'理論／數值模擬 · 無實體實驗資料     |     {i+1:02d} / {len(slides)}'
  text(slide,.7,7.05,12,.25,foot,10,muted);pdftext(50,508,foot,10,muted)
  slide.notes_slide.notes_text_frame.text=d['notes'];pdf.showPage()
 prs.save(out/'research-presentation.pptx');pdf.save()
 # Standalone web deck (figures relative, no CDN).
 sections=[]
 for i,d in enumerate(slides):
  figure=f'<img src="figures/{d["figure"]}" alt="{html.escape(d["title"])}">' if d['figure'] else ''
  links=' '.join(f'<a href="{html.escape(u)}">{html.escape(l)}</a>' for l,u in d['links'])
  sections.append(f'<section id="slide-{i+1}"><small>{html.escape(d["kicker"])}</small><h1>{html.escape(d["title"])}</h1><div class="body {"withfig" if figure else ""}">{figure}<ul>'+''.join('<li>'+html.escape(t)+'</li>' for t in d['bullets'])+f'</ul></div><nav>{links}</nav><footer>理論／數值模擬 · 無實體實驗資料　｜　{i+1} / {len(slides)}</footer><details><summary>講者備註</summary>{html.escape(d["notes"])}</details></section>')
 deck='''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>中間軸為何翻轉？研究簡報</title><style>*{box-sizing:border-box}body{margin:0;background:#102b46;color:#102b46;font-family:"WenQuanYi Zen Hei","Microsoft JhengHei",sans-serif}section{position:relative;background:#f7fafc;width:min(96vw,1440px);min-height:810px;margin:24px auto;padding:48px 55px;break-after:page}small{color:#007f88;font-weight:bold}h1{font-size:38px;margin:25px 0 35px}.body{font-size:26px;line-height:1.65}.withfig{display:grid;grid-template-columns:68% 32%;font-size:20px;align-items:start}.body img{width:100%;object-fit:contain;max-height:530px}li{margin-bottom:25px}nav{margin-top:25px;display:flex;gap:24px;flex-wrap:wrap}a{color:#007f88}footer{margin-top:30px;font-size:14px;color:#52677a}details{font-size:15px;margin-top:20px;line-height:1.7}@media(max-width:700px){section{padding:25px;min-height:auto}.withfig{display:block}h1{font-size:28px}.body{font-size:20px}}@media print{body{background:white}section{width:100%;margin:0;min-height:95vh}details{display:none}} </style>'''+''.join(sections)+'''<script>let current=0;document.addEventListener('keydown',e=>{if(e.key==='ArrowRight'||e.key==='PageDown'){current=Math.min(current+1,document.querySelectorAll('section').length-1)}else if(e.key==='ArrowLeft'||e.key==='PageUp'){current=Math.max(0,current-1)}else{return}e.preventDefault();document.querySelectorAll('section')[current].scrollIntoView()})</script></html>'''
 (out/'presentation.html').write_text(deck)
 report=['# 中間軸旋轉研究：理論與數值成果\n','更新：2026-10-28。所有量化結果為數值模擬，尚無實體實驗資料。\n',f'共 {len(s["cases"])} 組補充研究案例，另有完整尺度、門檻及收斂研究。\n']
 for i,d in enumerate(slides):
  report+=['\n## '+str(i+1)+'. '+d['title']+'\n','\n'.join('- '+t for t in d['bullets'])+'\n','\n'+d['notes']+'\n']
  if d['figure']:report+=['\n![數值模擬圖](figures/'+d['figure']+')\n']
  for label,url in d['links']:report+=['\n['+label+']('+url+')\n']
 report+=['\n## 完整重現命令\n','```bash\npython3 -m pip install -r requirements.txt -r tools/presentation-requirements.txt\npython3 -m unittest discover -s tests -p "test_*.py" -v\nnode --test tests/test_workbench.js\npython3 tests/browser_workbench.py\npython3 simulation/scaling_study.py\npython3 simulation/complete_study.py --output simulation/output/NEW_COMPLETE_RUN\npython3 tools/build_research_presentation.py --study simulation/output/NEW_COMPLETE_RUN --scaling simulation/output/YOUR_NEW_SCALING_RUN\n```\n','重現瀏覽器驗證需另安裝 Playwright 與 Chromium。PowerPoint 使用文泉驛正黑；PDF 已嵌入字型。產出 PDF/字型路徑以 Ubuntu 環境為基準。\n']
 (out/'research-report.md').write_text('\n'.join(report))
 (out/'index.html').write_text('''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>中間軸研究完整交付</title><style>body{font-family:system-ui,sans-serif;max-width:920px;margin:70px auto;padding:24px;background:#f5f9fb;color:#102b46;line-height:1.8}h1{font-size:38px}a{color:#007f88}li{margin:14px 0}.note{padding:20px;background:#e7f2f2;border-radius:12px}</style><h1>中間軸為何翻轉？</h1><p>完整理論與數值研究簡報｜2026-10-28</p><p class="note">已完成六個研究問題的理論與數值分析。所有圖表均來自數值積分；尚無實體實驗量測。簡報內附可點擊網站與 HTML 下載連結；PowerPoint 另嵌入 HTML 附件。</p><ul><li><a href="research-presentation.pptx">PowerPoint 簡報（含講者備註與 HTML 附件）</a></li><li><a href="research-presentation.pdf">PDF 簡報</a></li><li><a href="presentation.html">直接瀏覽網頁簡報</a></li><li><a href="research-bundle.zip">下載完整交付包 ZIP</a></li><li><a href="simulator.html" download>單檔離線模擬器 HTML</a> · <a href="/">線上模擬器</a></li><li><a href="baseline-config.json" download>基準案例設定</a></li><li><a href="research-report.md">詳細研究報告</a></li><li><a href="research-data.zip">原始數值資料與來源快照</a></li><li><a href="manifest.json">檔案雜湊與版本資訊</a> · <a href="delivery-validation.json">交付驗證紀錄</a></li></ul><p>離線使用：下載 HTML 後以瀏覽器開啟；或解壓完整交付包。PowerPoint 的內嵌附件需桌面軟體支援，其他環境可用同附 HTML。</p></html>''')
 # Version public download links by content so previous CDN objects cannot shadow a new delivery.
 portal=(out/'index.html').read_text()
 for f in sorted(out.iterdir()):
  if f.is_file() and f.name!='index.html':
   version=hashlib.sha256(f.read_bytes()).hexdigest()[:12]
   portal=portal.replace('href="'+f.name+'"','href="'+f.name+'?v='+version+'"')
 (out/'index.html').write_text(portal)
 manifest=dict(engine_revision=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),study=str(args.study.relative_to(ROOT)),scaling=str(args.scaling.relative_to(ROOT)),vendor_sha256=vendor,files={})
 for f in sorted(out.rglob('*')):
  if f.is_file() and f.name not in ['manifest.json','research-bundle.zip','delivery-validation.json']:manifest['files'][str(f.relative_to(out))]=hashlib.sha256(f.read_bytes()).hexdigest()
 (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 with zipfile.ZipFile(out/'research-bundle.zip','w',zipfile.ZIP_DEFLATED) as z:
  for f in sorted(out.rglob('*')):
   if f.is_file() and f.name!='research-bundle.zip':z.write(f,f.relative_to(out))
 print(f'{len(slides)} slides; {len(s["cases"])} supplementary cases; deliverables: {out}')

if __name__=='__main__':main()
