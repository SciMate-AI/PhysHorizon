from physhorizon import Bundle, evaluate, replay

bundle = Bundle.load("examples/free_fall/guarantees.bundle.json")
assessment = evaluate(bundle)
print(assessment["enclosures"])
print(assessment["guarantee"])
print(assessment["acceptance"])
replayed = replay(bundle, assessment)
print(replayed["verdict"])
