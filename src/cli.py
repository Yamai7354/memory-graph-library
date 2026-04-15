from __future__ import annotations

import argparse
import json
from pathlib import Path
import uvicorn

from src.bundle_service import export_bundle, import_bundle, write_bundle_file, read_bundle_file
from src.hygiene_service import run_hygiene
from src.db import neo4j_client
from src.cypher_loader import iter_cypher_files, load_cypher_file


BASE_DIR = Path(__file__).resolve().parent.parent
SCHEMA_DIR = BASE_DIR / "schemas"
SEED_DIR = BASE_DIR / "seeds"


def cmd_bootstrap(_: argparse.Namespace) -> None:
    neo4j_client.verify_connectivity()
    print("[ok] neo4j connectivity verified")


def cmd_load_graph(_: argparse.Namespace) -> None:
    neo4j_client.verify_connectivity()
    with neo4j_client.session() as session:
        for directory in (SCHEMA_DIR, SEED_DIR):
            for cypher_file in iter_cypher_files(directory):
                print(f"[load] {cypher_file.relative_to(BASE_DIR)}")
                for statement in load_cypher_file(cypher_file):
                    session.run(statement).consume()
    print("[done] graph loaded")


def cmd_serve_api(args: argparse.Namespace) -> None:
    uvicorn.run(
        "src.api:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


def cmd_export_bundle(args: argparse.Namespace) -> None:
    bundle = export_bundle(namespace=args.namespace, project_id=args.project_id)
    write_bundle_file(bundle=bundle, output_path=Path(args.output))
    print(f"[done] exported bundle to {args.output}")


def cmd_import_bundle(args: argparse.Namespace) -> None:
    bundle = read_bundle_file(Path(args.input))
    result = import_bundle(bundle=bundle)
    print(json.dumps(result, indent=2))


def cmd_maintenance(args: argparse.Namespace) -> None:
    result = run_hygiene(
        namespace=args.namespace,
        project_id=args.project_id,
        decay_window_days=args.decay_window_days,
        decay_weight=args.decay_weight,
        dry_run=args.dry_run,
        resolve_duplicates=args.resolve_duplicates,
        apply_retention_rules=args.apply_retention,
        snapshot_health=args.snapshot_health,
    )
    print(json.dumps(result, indent=2, default=str))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mgl", description="Memory Graph Library operator CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    bootstrap = sub.add_parser("bootstrap", help="Verify database connectivity")
    bootstrap.set_defaults(func=cmd_bootstrap)

    load_graph = sub.add_parser("load-graph", help="Load schema and seed files")
    load_graph.set_defaults(func=cmd_load_graph)

    serve_api = sub.add_parser("serve-api", help="Run the FastAPI service")
    serve_api.add_argument("--host", default="0.0.0.0")
    serve_api.add_argument("--port", type=int, default=8080)
    serve_api.add_argument("--reload", action="store_true")
    serve_api.set_defaults(func=cmd_serve_api)

    export_cmd = sub.add_parser("export-bundle", help="Export a namespace/project bundle to JSON")
    export_cmd.add_argument("--namespace", required=True)
    export_cmd.add_argument("--project-id", default=None)
    export_cmd.add_argument("--output", required=True)
    export_cmd.set_defaults(func=cmd_export_bundle)

    import_cmd = sub.add_parser("import-bundle", help="Import a JSON bundle")
    import_cmd.add_argument("--input", required=True)
    import_cmd.set_defaults(func=cmd_import_bundle)

    maintenance = sub.add_parser("maintenance", help="Run hygiene manually")
    maintenance.add_argument("--namespace", required=True)
    maintenance.add_argument("--project-id", default=None)
    maintenance.add_argument("--decay-window-days", type=int, default=30)
    maintenance.add_argument("--decay-weight", type=float, default=0.5)
    maintenance.add_argument("--dry-run", action="store_true")
    maintenance.add_argument("--resolve-duplicates", action="store_true", default=True)
    maintenance.add_argument("--apply-retention", action="store_true", default=True)
    maintenance.add_argument("--snapshot-health", action="store_true", default=True)
    maintenance.set_defaults(func=cmd_maintenance)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
