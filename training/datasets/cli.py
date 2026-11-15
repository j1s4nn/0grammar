"""Build every P1 dataset, then write cards, splits and the manifest."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable

from . import builders, registry
from . import manifest as manifest_writer


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gec-rows", type=int, default=20_000)
    parser.add_argument("--vibe-per-register", type=int, default=2_000)
    parser.add_argument("--tone-per-tone", type=int, default=4_000)
    parser.add_argument("--skip-registry", action="store_true")
    parser.add_argument("--skip-entailment", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)

    if not args.skip_registry:
        print(json.dumps({"registry": registry.build()}, indent=2))
    result = builders.build_all(
        gec_rows=args.gec_rows,
        vibe_per_register=args.vibe_per_register,
        tone_per_tone=args.tone_per_tone,
        entailment=not args.skip_entailment,
    )
    manifest = manifest_writer.write(result)
    summary = {
        name: {
            "rows": record["rows"],
            "splits": record["splits"],
            "dedup_removed": record["dedup"]["removed"],
            "contamination_flagged": record["contamination"]["flagged_rows"],
            "sha256": record["sha256"],
        }
        for name, record in result.items()
    }
    print(json.dumps({"datasets": summary, "manifest": "data/manifest.json"}, indent=2))
    return 0 if manifest["dataset_count"] == len(result) else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main(sys.argv[1:]))
