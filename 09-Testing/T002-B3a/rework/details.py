"""Render review details directly from approved intermediate PDFs at 300 dpi."""
from pathlib import Path
import json
import subprocess

here=Path(__file__).resolve().parent
for label,part in (("primary","D002-API闭环/design-gate/example-15-1"),("beta","T002-shaft-beta")):
    directory=Path("08-Projects")/part/"runs/b2r-b/annotations"
    def read(name):
        return json.loads((directory/name).read_text("utf8"))
    data=read("reopened.json")
    for slot,(x,y) in zip(read("plan.json")["cuts"],data["views"][2:]):
        radius=slot["diameter"]/2
        left=x-radius-.009
        right=x+radius+.062
        top=y+max(radius+.016,.049)
        bottom=y-max(radius+.023,.046)
        def px(metres):
            return str(round(metres*300/.0254))
        subprocess.run(["pdftoppm","-singlefile","-png","-r","300","-x",px(left),
                        "-y",px(.420-top),"-W",px(right-left),"-H",px(top-bottom),
                        str(directory/"annotations.pdf"),str(here/(label+"-"+slot["label"]))],check=True)
