# Add a theory or theorem

The repository's external community example contains a complete independently
registered package. Its theorem starts from one-dimensional fixed-mass impulse
balance and proves the exact absolute velocity change. The law is a premise,
not an automatically discovered fact.

From a source checkout:

```sh
python examples/community_package/run.py --without-lean
physhorizon setup-lean
python examples/community_package/run.py
```

The first run reports pending formal verification. The second must produce a
real passing certificate and replay. No source change to the built-in catalogue
is required. The example also has its own pyproject.toml: install it locally with
python -m pip install --no-deps -e examples/community_package, then run
physhorizon-community-impulse. It is not published as a separate PyPI package.

## The pieces

1. Choose a namespaced package ID and resource ID, such as
   `community.impulse/velocity_change`.
2. State the full quantified Lean proposition and proof. Preserve positivity,
   regularity, domain, and modeling-law hypotheses.
3. Create a `ResourceDescriptor` bound to package contents and theorem contents.
4. Register a builder that returns a fixed-version `Bundle`.
5. Register the adapter and actual checker explicitly in a `Registry`.
6. Use `evaluate(bundle, registry)` and `replay(bundle, assessment, registry)`.
7. Add rejection cases and document scope. Supply license information for reused
   proofs or scientific code.

Registration is Python code maintained by the caller. JSON cannot select an
arbitrary import or execute a proof source. Resource search marks hits unchecked;
only the actual checker supplies evidence.

A small ordinary Python distribution can package these modules independently.
Automatic installation, remote plugin discovery, and arbitrary third-party Lean
module resolution are not implemented. The example deliberately uses the
installed formal environment and a self-contained statement/proof wrapper.
