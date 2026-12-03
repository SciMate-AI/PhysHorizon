from physhorizon import Bundle, evaluate, replay

# [start:free-fall]
bundle = Bundle.load("examples/free_fall/guarantees.bundle.json")
assessment = evaluate(bundle)
# [end:free-fall]
print(assessment["enclosures"])
print(assessment["guarantee"])
print(assessment["acceptance"])
replayed = replay(bundle, assessment)
print(replayed["verdict"])
