"""Calibrated operator-supplied point conversions; no autonomous 'exact' vision claims."""
import json
import math
from pathlib import Path
from common import REVIEW, dumps, log, write_csv

def calibrated_points(input_path,output_path):
    """Input JSON: x/y:{pixel0,value0,pixel1,value1,scale}; points:[[px,py]]."""
    data=json.loads(Path(input_path).read_text(encoding="utf-8"))
    def convert(pixel,axis):
        p0,p1=axis["pixel0"],axis["pixel1"]
        if p0==p1:
            raise ValueError("Calibration pixels must differ")
        v0,v1=axis["value0"],axis["value1"]
        fraction=(pixel-p0)/(p1-p0)
        if axis.get("scale","linear")=="log10":
            if min(v0,v1)<=0:
                raise ValueError("Log calibration values must be positive")
            return 10**(math.log10(v0)+fraction*(math.log10(v1)-math.log10(v0)))
        if axis.get("scale","linear")!="linear":
            raise ValueError("Supported scales: linear, log10")
        return v0+fraction*(v1-v0)
    rows=[{"x":convert(point[0],data["x"]),"y":convert(point[1],data["y"]),"pixel_x":point[0],"pixel_y":point[1],"source_type":"B","review_status":REVIEW} for point in data["points"]]
    write_csv(output_path,rows,["x","y","pixel_x","pixel_y","source_type","review_status"])
    Path(str(output_path)+".provenance.json").write_text(dumps({"input":data,"method":"operator-supplied axis calibration and picked pixels; not exact author-reported values","review_status":REVIEW}),encoding="utf-8")
    log("calibrated_digitization",points=len(rows),output=str(output_path))
    return {"points":len(rows),"output":str(output_path)}

def image_scale_measurements(input_path,output_path):
    """Input scale_bar_pixels, scale_bar_length, unit, measurements [{label,pixels}]."""
    data=json.loads(Path(input_path).read_text(encoding="utf-8"))
    if data["scale_bar_pixels"]<=0 or data["scale_bar_length"]<=0:
        raise ValueError("Scale bar pixels and physical length must be positive")
    factor=data["scale_bar_length"]/data["scale_bar_pixels"]
    rows=[{"label":point["label"],"pixels":point["pixels"],"value":point["pixels"]*factor,"unit":data["unit"],"source_type":"C","review_status":REVIEW,"source_image":data.get("source_image"),"source_locator":data.get("source_locator")} for point in data["measurements"]]
    write_csv(output_path,rows,["label","pixels","value","unit","source_type","review_status","source_image","source_locator"])
    Path(str(output_path)+".provenance.json").write_text(dumps({"calibration":data,"method":"human-selected pixel measurements; no automatic segmentation asserted","review_status":REVIEW}),encoding="utf-8")
    log("image_scale_measurements",measurements=len(rows),output=str(output_path))
    return {"measurements":len(rows),"output":str(output_path)}
