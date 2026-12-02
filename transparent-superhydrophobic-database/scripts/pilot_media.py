"""Evidence-preserving panel crops and calibrated published-curve digitization."""
from pathlib import Path
from PIL import Image
import numpy as np
import json,csv,zipfile,hashlib
root=Path(__file__).resolve().parents[1]
project=root
data=json.loads((project/'raw_data/extractions/research_root.json').read_text(encoding='utf-8'))
paper=data['papers'][0]
paper['si_status']='open_supplement_downloaded'
samples={s['sample_label']:s for s in paper['samples']}
panels=[]
def crop(figure,sub,box,label,modality,scale=None):
 src=project/f'images/original/ma18245601_fig{figure}.png'
 im=Image.open(src)
 box=tuple(int(v) for v in box)
 out=project/f'images/processed/ma18245601_fig{figure}_{sub}.png';out.parent.mkdir(parents=True,exist_ok=True)
 im.crop(box).save(out)
 meta={'figure':figure,'subpanel':sub,'sample_label':label,'crop_box_px':box,'source_path':str(src.relative_to(project)).replace('\\','/'),'output_path':str(out.relative_to(project)).replace('\\','/'),'width_px':box[2]-box[0],'height_px':box[3]-box[1],'scale_bar_nm':scale,'operation':'rectangular_crop_only; original preserved; scale bar retained; no enhancement','review_status':'needs_human_review','license':'CC BY 4.0','source_url':paper['url']}
 panels.append(meta)
 for f in samples[label]['figures']:
  if f['figure_label']==f'Figure {figure}' and f['subpanel']==sub:
   f.update(processed_path=meta['output_path'],width_px=meta['width_px'],height_px=meta['height_px'],scale_bar_nm=scale,crop_box_px=box)

# Boxes read from the full-resolution figures; the SEM scale bars lie inside.
for i,label in enumerate(['S20_50','S20_70','S20_90']):
 x0=[24,1019,2005][i];x1=[1008,1993,2977][i]
 crop(4,chr(97+i),(x0,18,x1,750),label,'SEM',500)
 crop(4,chr(100+i),(x0,790,x1,1470),label,'AFM_3D')

# Digitize Figure 3e without changing the author's ambiguous y-axis label.
# Plot bounds independently located from the black axis pixel counts.
im=np.asarray(Image.open(project/'images/original/ma18245601_fig3.png').convert('RGB'))
left,right,top,bottom=1429,2393,988,1763
R,G,B=im[:,:,0].astype(int),im[:,:,1].astype(int),im[:,:,2].astype(int)
masks={
 'S20_50':(R<100)&(G>60)&(G<170)&(B>110)&(B>R+35),
 'S20_70':(R>185)&(G>35)&(G<175)&(B>35)&(B<185)&(R>G+50),
 'S20_90':(R>170)&(G>100)&(G<205)&(B<100)&(R>G+25),
}
curve_manifest=[]
for label,mask in masks.items():
 mask[:top+3,:]=False;mask[bottom-2:,:]=False;mask[:,:left+3]=False;mask[:,right-3:]=False
 mask[1390:1590,2100:2395]=False # printed legend; not data
 points=[]
 for wave in range(310,796,5):
  x=left+(wave-300)*(right-left)/500
  region=mask[top+3:bottom-2,max(left+3,round(x)-2):min(right-2,round(x)+3)]
  yy=np.where(region)[0]+top+3
  if len(yy)==0:continue
  y=float(np.median(yy));val=(bottom-y)*10/(bottom-top)
  points.append({'wavelength_nm':wave,'reported_ratio_percent':round(val,4),'pixel_x':round(x,3),'pixel_y_median':y,'pixel_y_min':int(yy.min()),'pixel_y_max':int(yy.max()),'pixel_quantization_percent':round(10/(bottom-top),5),'source_type':'B','review_status':'needs_human_review'})
 path=project/f'spectra/digitized/ma18245601_fig3e_{label}.csv';path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(points[0]));w.writeheader();w.writerows(points)
 note='Caption calls panel haze vs wavelength, but y-axis prints T_regular/T_total (%). Preserve ratio label; resolve this inconsistency before treating it as haze. Color-pixel median digitization at 5 nm spacing, 310–795 nm, no smoothing or interpolation; not author-supplied raw spectrum.'
 samples[label]['spectra']=[s for s in samples[label].get('spectra',[]) if s.get('source_locator')!='Figure 3e']; samples[label].setdefault('spectra',[]).append({'property':'reported_Tregular_over_Ttotal_ratio','path':str(path.relative_to(project)).replace('\\','/'),'x_unit':'nm','y_unit':'percent','source_locator':'Figure 3e','source_type':'B','method':'calibrated_color_pixel_digitization','notes':note,'source_url':paper['url'],'review_status':'needs_human_review','point_count':len(points)})
 curve_manifest.append({'sample_label':label,'path':str(path.relative_to(project)).replace('\\','/'),'point_count':len(points),'plot_bounds_px':[left,top,right,bottom],'x_calibration':[300,800],'y_calibration':[0,10],'note':note,'license':'CC BY 4.0'})

(project/'images/crop_manifest.json').write_text(json.dumps(panels,ensure_ascii=False,indent=2),encoding='utf-8')
(project/'spectra/digitization_manifest.json').write_text(json.dumps(curve_manifest,ensure_ascii=False,indent=2),encoding='utf-8')
archive=project/'literature/supporting/ma18245601-supplement'
with zipfile.ZipFile(archive) as z:
 for n in z.namelist():
  if n.endswith('.pdf'):
   (archive.parent/'ma18245601-supplementary.pdf').write_bytes(z.read(n))
paper['notes']=paper['notes'].split(' Figure 3d')[0]+' Figure 3d bar heights appear inconsistent with baseline numerical summary. Figure 3e y-axis T_regular/T_total is inconsistent with caption haze; digitized curves quarantined for review. SEM crops are machine-input candidates only after panel and scale review.'
(project/'raw_data/extractions/research_root.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
print('Cropped',len(panels),'panels; digitized',sum(c['point_count'] for c in curve_manifest),'points over',len(curve_manifest),'curves')
