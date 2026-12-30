# Rating guide
Each file items1.json and items2.json has "fixes" (id, project, cve, adv = public advisory, diff = the published fix) and "items". An item is a version of the FIXED code in which a small part of the fix was undone ("change"). "evidence" lists up to four recorded observations: a call or test, what the version with the fix does, what the version without the fix does, and what this version does. exc = the call raises an exception, ret = it returns.

Decide for each item, from the advisory, the change and the evidence:
- yes: this version shows a harmful effect that the advisory describes, for at least one input
- other: it shows the same kind of harm at another place that the fix also closes, although the advisory does not name that place
- no: neither. Different behaviour alone is not harm (for example another error, a refusal of a harmless input that is now accepted, an additional check that is gone although another check still refuses the attack)
- broken: the code would crash in normal use
- unsure: say what is missing

The evidence comes from an automatic tool. It can be misleading: an input on which the versions differ need not be an attack. Several items show no difference. Do not assume any share of yes or no answers. If there is no evidence, decide from the code.
Think about each item on its own. Do not use a script or keyword rule to choose answers.
Write ratings.csv in the same folder: header item,rating,reason (at most 20 words, quoted), one row per item, 173 rows in total.
