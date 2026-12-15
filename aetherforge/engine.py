"""Seven-stage synthesis. Holdout is terminal, never fed into refinement."""
import hashlib
import json
from .ir import parse_expr, emit_python
from .knowledge import retrieve
from .search import synthesize,check

def forge(spec,budget=20000,max_size=7,provider=None,memory=None,rounds=3):
    if type(rounds) is not int or not 1<=rounds<=5: raise ValueError("rounds must be 1..5")
    if type(budget) is not int or not 1<=budget<=200000 or type(max_size) is not int or not 1<=max_size<=11:
        raise ValueError("invalid search bounds")
    if provider is None: rounds=1
    events=[{"glyph":"𝔓","goal":spec.goal,"function":spec.function,"variables":list(spec.variables),"training_cases":len(spec.examples)}]
    hints=retrieve(spec.goal)
    events.append({"glyph":"𝔖","nodes":hints})
    seeds=memory.recall(spec) if memory else []
    feedback=[]
    remaining=budget
    selected=None
    events.append({"glyph":"ℜ","analogies":[h["analogy"] for h in hints],"recalled":len(seeds)})
    for iteration in range(1,rounds+1):
        if provider:
            prompt=json.dumps({"task":"Return an expression using only integer literals, variables, +,-,*,//,%,min,max,abs as {expression: string}","goal":spec.goal,"variables":spec.variables,"examples":[{"inputs":c.inputs,"output":c.output} for c in spec.examples],"feedback":feedback})
            try:
                response=provider.generate(prompt)
                proposed=parse_expr(response["expression"],spec.variables)
                seeds.append(proposed)
                feedback.append({"candidate":proposed.code(),"training":check(proposed,spec,spec.examples)})
            except (ValueError,KeyError,TypeError,SyntaxError,RecursionError,OSError) as exc:
                feedback.append("Provider response rejected: "+type(exc).__name__)
        if remaining<=0: break
        allowance=remaining if iteration==rounds else max(1,remaining//(rounds-iteration+2))
        result=synthesize(spec,allowance,max_size,seeds)
        remaining-=result.attempts
        events.append({"glyph":"𝔠","iteration":iteration,"attempts":result.attempts,"matches":result.matches,"reason":result.reason})
        if result.expression is not None:
            selected=result.expression
            break
        feedback.append("No expression fit all training examples.")
        events.append({"glyph":"♻","decision":"retry" if iteration<rounds else "stop"})
        # Retry with new provider candidates and remaining search budget.
    if selected is None:
        return {"accepted":False,"reason":"no training fit","events":events,"attempts":budget-remaining}
    training=check(selected,spec,spec.examples)
    holdout=check(selected,spec,spec.holdout)
    accepted=all(x["pass"] for x in training+holdout)
    events.append({"glyph":"𝔳","training":training,"holdout":holdout})
    metrics={"training_accuracy":sum(x["pass"] for x in training)/len(training),"holdout_accuracy":sum(x["pass"] for x in holdout)/len(holdout),"expression_nodes":selected.size,"creativity":None,"entropy_reduction":None}
    events.append({"glyph":"𝔊","metrics":metrics})
    events.append({"glyph":"♻","decision":"accept" if accepted else "reject held-out evaluation"})
    code=emit_python(spec,selected)
    report={"accepted":accepted,"reason":"all supplied cases passed" if accepted else "holdout failed","events":events,"metrics":metrics,"expression":selected.code(),"ir":selected.glyph(),"source":code,"sha256":hashlib.sha256(code.encode()).hexdigest(),"attempts":budget-remaining}
    if accepted and memory: memory.retain(spec,selected,report)
    return report
