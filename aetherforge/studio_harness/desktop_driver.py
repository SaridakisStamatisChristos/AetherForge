import json
import sys
import tkinter as tk

def main():
    actions=json.load(sys.stdin)
    sys.path.insert(0,"/workspace")
    from app import create_app
    root=tk.Tk()
    try:
        create_app(root);root.update_idletasks();root.update()
        output=[]
        for a in actions:
            widget=root.nametowidget(a["selector"])
            op=a["action"]
            if op=="fill":
                widget.delete(0,"end");widget.insert(0,a["value"])
            elif op=="click":widget.invoke()
            elif op=="text":output.append(str(widget.cget("text")))
            elif op=="value":output.append(str(widget.get()))
            else:raise ValueError("invalid action")
            root.update_idletasks();root.update()
        print(json.dumps(output,ensure_ascii=False))
    finally:root.destroy()
if __name__=="__main__":main()
