# false-battery

Run the component contracts together and check whether the evidence still belongs to the right decision. The decisive counterexample swaps two intact review bundles. Every individual digest and every aggregate count survives. The ledger tickets expose the swap.

## Run

Use Git and Python 3.11+ on Linux with read access to the [pinned repositories](sources.json). Run one instance per checkout. The first run downloads source and executes trusted project code and fixture workers locally.

```sh
python3 battery.py
python3 battery.py --offline
```

The second command reuses the verified snapshot. A fresh checkout starts a separate cache. Inspect `report.json` for named results, each F01–F15 verdict, the three review records and the reduction map. `run.log` contains individual test diagnostics. The standalone process returns 0 for PASS, 1 for a falsified assertion and 2 for HOLD. Treat any interrupted or other nonzero run as unqualified. Read the report for this invocation only.

## Scope and ownership

The [inventory](inventory.json) pins Horus, Lovelace and Chiron; Chiron supplies the remaining dependency revisions. The observation checks run against the Parallax code that ships with Horus, pinned by hash in the inventory and loaded from the pinned Horus revision. The runner verifies 141 source files before and after execution. To change scope, review the charter, oracle, source hashes, inventory and frozen manifest together. A local hash checks consistency within a trusted checkout. It cannot authenticate a replaced checkout.

| Owner | Executions | Duty |
|---|---:|---|
| Parallax observation | 7 + 2 | Evaluate 64 controller assignments and 256 transitions. Exercise causal completion and conflict handling. |
| Horus | 7 + 1 | Check dispatch, acknowledgments, vetoes, invalidation, staleness and receipt fields. |
| Lovelace | 10 | Check Parallax, including 243 evidence combinations, regret and trajectory boundaries. |
| Chiron | 19 | Verify installation, doctrine, convergence and transport through delivery with fixture actors. |
| Battery | 4 | Challenge hidden reads, finite propagation, evidence recovery and cross-component substitutions. |

Three oracle tests run first. A HOLD or FAIL **inside a scenario** can be the correct behavior. The battery passes that scenario only if the actual response matches the expected response.

## Triple Hecate expansion and reduction

Start with the [original fifteen falsifiers](https://github.com/andyfunke/parallax/blob/3639e7bc667793527620b284a52fbce7c752c90f/PROOF.md#L64-L78). Expand each into the named witnesses needed to decide it. F08 needs three observations covering duplicate send, unfinished return and a missing acknowledgment through the host. F09 requires challenging an omitted environmental dependency. F13 needs an explicit finite stop bound.

| IDs | Shared experiment |
|---|---|
| F01, F15 | Compare every controller assignment with an independent Boolean oracle |
| F02–F06 | Check incremental results, current inputs, fired indices and fresh compilation on every transition |
| F07, F11 | Withhold a required child |
| F08 | Combine conflicts, overlap and the host acknowledgment test |
| F09 | Show a blind pair with Archimedes, then revoke a watched absence while changing unrelated noise |
| F10, F14 | Finish a sibling while another is in flight, then invalidate the completed epoch |
| F12 | Inject a wrong revision or node |
| F13 | Toggle chains of depths 1, 2, 7, 32 and 96 and require exactly one visit per affected gate |

**Preservation proof.** Cost is named method executions for this mapping. There are 20 required (ID, method) pairs. A candidate run covers exactly the pairs naming its method. The pinned Archimedes minimum-suite search selects ten methods. Each owns at least one pair no other method covers. Removing any one loses a mandatory witness. The aliases in the report preserve every association. These ten runs are already included in the 50, so no rerun is needed. This minimum concerns the frozen mapping only.

## Megistus reconstruction

The downward promise requires every named check once and three complete observations of the commissioned review. The upward check captures actual Chiron session records before cleanup, recomputes the evidence digest, matches the actor, phase, ticket and manifest authority, and derives the expected result independently of the reported label.

| Fixture | Expected credit verdict | Trajectory |
|---|---|---|
| Witnessed success, utility 40 against 70 | FAIL | FLOW |
| Same success, utility 70 against 70 | PASS | FLOW |
| Old evidence revision | HOLD | OBSERVE |

A bijection on required test IDs rejects missing and duplicated work. Distinct tickets and exact scenario coverage reject replay. Swapping the source and advice together keeps each bundle internally valid while breaking its enclosing ticket. Reordering intact observations remains valid. Recomputing a digest after changing a recipient, action, revision, verification, join or hit must still fail. These checks exercise the battery’s own observer. They do not assert that a production host detects every such fault.

**Limits.** This is a standalone qualification command. It does not modify Chiron's release policy, dispatch real models, grant rewards or run the entire Horus regression suite. F09 demonstrates a bounded reader and F13 checks finite DAGs. Live host dependency completeness, external liveness, trusted production witnesses and independent approval remain open.

## Mandatory Horus release adapter

Horus pins a copy of `release.py`. Each delivery attempt runs the frozen 50 checks in a fresh temporary directory and verifies the report against the exact inventory and independent receipt judge. The fixture revision predates this gate so fixture delivery cannot recursively launch another battery. Horus separately reconstructs the live candidate and all retained TestGen obligations before and after the run.

Set `FALSE_BATTERY_HOME` to an absolute path to this checkout after running `python3 battery.py` once for offline releases. A configured but invalid directory blocks release. Without it, the adapter fetches the pinned runner and its sources. Prior reports are ignored. The host must protect the checkout, reference store, session and final delivery from concurrent edits. The receipt covers declared inputs only.
