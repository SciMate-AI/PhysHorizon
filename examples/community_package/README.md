# A separately registered community theorem package

This example adds one universal theorem without modifying PhysHorizon's
built-in catalogue. From positive fixed mass and the one-dimensional impulse
balance, it proves the exact absolute velocity change. No mass, velocity,
impulse value, or tolerance is preselected.

From an installed package or editable checkout:

```sh
python examples/community_package/run.py --without-lean
physhorizon setup-lean
python examples/community_package/run.py
```

The first command preserves independent structure checks and reports the proof
as pending. The second run uses an actual Lean checker, expected-type audit,
transitive-axiom audit, evidence DAG, and re-execution.

[extension.py](extension.py) defines a versioned package, fixed theorem/proof,
immutable resource descriptor, request builder, adapter, and checker.
Registration is explicit Python code. The framework does not import a module
named by untrusted JSON, execute code found by search, or automatically adopt
an unknown physical law.

The impulse balance is a quantified model premise. This theorem does not prove
that an arbitrary experiment obeys that law. Its exact state/update contract is
what makes the result reusable.

See the [contribution tutorial](../../site_docs/contributing/theory-package.md).

## Install as an independent local package

After installing PhysHorizon itself, run from a checkout:

```sh
python -m pip install --no-deps -e examples/community_package
physhorizon-community-impulse --without-lean
physhorizon-community-impulse
```

This is a local example distribution; it is not uploaded to PyPI. A real external
package can adopt its own namespace and release cycle. The command registers its
own index and registry explicitly rather than changing the built-in CLI globally.
