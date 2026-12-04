# AI assistance audit

OpenAI Codex (GPT-6 family, as identified by the active assistant environment) assisted with option selection, reference review, architecture, source implementation, synthetic inputs, automated tests, optimization and documentation. No additional AI coding utility or delegated subagent was used. The exact backend model release identifier was not exposed, so no more specific model label is asserted. The candidate must review, understand and take responsibility for the delivered work before submitting it.

## Observed bug: solver precision rejected by validation

The first implementation accepted at most 40 significant digits in its decimal validation helper while the solver used a 50-digit context. An actual smoke test priced a par bond successfully, then `yield_to_maturity` raised a ValueError after bisection generated a longer intermediate value. The validation helper was rejecting the engine's own correctly formed Decimal.

The fix aligned accepted numerical precision with the 50-digit calculation contract and allowed sufficiently small finite intermediates. Regression test `test_solver_roundtrip_long_intermediates_regression` prices at a known yield, inverts the resulting clean price and checks recovery. Separate tests cover negative and zero yield, invalid targets and explicit iteration failure.

## Observed bug: spurious variance in constant demand

The first log-log estimator computed the average of repeated Decimal logarithms, then used the tiny rounding residue as real total variance. `test_constant_demand` expected the declared perfect-constant-fit convention but observed R-squared zero. The fix identifies identical source quantities after checking price variation, returning elasticity zero, the common log quantity and R-squared one. This is an explicit reporting convention for a statistically degenerate response, not a claim of predictive explanatory power.

## Incorrect test assumption: exact transcendental-path equality

The first curve interpolation test required exact equality between two algebraically equivalent expressions evaluated with a different sequence of finite-precision Decimal operations. It differed in the last reported digit. The assertion was corrected to a `1e-48` absolute tolerance for that small log-discount value. No business-rule mismatch was hidden; the numerical contract and the operation-order limitation are documented. A separate 80-digit oracle checks the optimized discount path.

## Environment correction

Initial interpreter discovery displayed a different patch version than the actual executing Python reported through `sys.version`. The final runtime pin follows the verified execution environment, **CPython 3.12.16**, and benchmark metadata records it. Temporary-file tests were also moved into automatically cleaned, repository-local temporary directories because the desktop sandbox denied writes in its default temporary path.

## Performance evidence

The first implementation repeatedly scanned all nominal coupon intervals and recomputed logarithms inside fractional powers. Measured benchmarks motivated indexed day counts and reusable logarithms. The pre-optimization benchmark is preserved as `evidence/baseline-benchmark.json`; `evidence/benchmark.json` records the final implementation on the same workload seed and local environment. Runtimes vary, so the observed improvement is not a production SLA.
