"""Unified user-facing command line for Fortran MCP."""

import argparse
import json
import sys
from collections.abc import Sequence

from fortran_mcp import data_cli, diagnostics, source_cli
from fortran_mcp.providers import create_search_provider
from fortran_mcp.search import SearchError


def _port(value: str) -> int:
    number = int(value)
    if not 1 <= number <= 65535:
        raise argparse.ArgumentTypeError("port must be between 1 and 65535")
    return number


def _path(value: str) -> str:
    if not value.startswith("/"):
        raise argparse.ArgumentTypeError("HTTP path must start with /")
    return value


def _serve_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fortran-mcp serve", description="Serve Fortran MCP over Streamable HTTP"
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=_port, default=1957)
    parser.add_argument("--path", type=_path, default="/mcp")
    parser.add_argument(
        "--allowed-host",
        action="append",
        default=[],
        help="accepted HTTP Host header; repeat for multiple hosts",
    )
    return parser


def _search_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fortran-mcp search", description="Search the installed Fortran documentation"
    )
    parser.add_argument("query", help="words or a question to search for")
    parser.add_argument("--limit", type=int, default=5, help="maximum passages to print")
    parser.add_argument("--source-id", help="restrict to one registered source")
    parser.add_argument("--document-type", help="restrict to a document type, e.g. compiler-manual")
    parser.add_argument("--authority", help="restrict to normative, official, or community sources")
    parser.add_argument("--topic", help="restrict to a registered topic, e.g. build-system")
    parser.add_argument("--compiler", help="restrict to a compiler, for example gfortran")
    parser.add_argument("--source-version", help="restrict to a source version, for example 16.2")
    parser.add_argument(
        "--fortran-version", help="restrict to a Fortran standard, for example 2018"
    )
    parser.add_argument("--json", action="store_true", help="print results as JSON")
    return parser


def _search(options: argparse.Namespace) -> None:
    try:
        results = create_search_provider().search(
            options.query,
            limit=options.limit,
            source_id=options.source_id,
            compiler=options.compiler,
            source_version=options.source_version,
            fortran_version=options.fortran_version,
            document_type=options.document_type,
            authority=options.authority,
            topic=options.topic,
        )
    except (SearchError, RuntimeError, ValueError) as error:
        print(error, file=sys.stderr)
        raise SystemExit(1) from error

    if options.json:
        print(json.dumps([result.model_dump(mode="json") for result in results], indent=2))
        return
    if not results:
        print("No matching passages.")
        return
    for rank, result in enumerate(results, 1):
        headings = " > ".join(result.headings) or result.path
        print(f"{rank}. {result.source_title} {result.version} - {headings}")
        print(f"   {result.url}")
        print(f"   {result.path}:{result.line_start}-{result.line_end} ({result.authority.value})")
        print(result.text.strip())
        print()


def _help_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fortran-mcp",
        description="Serve and manage compact, cited Fortran documentation",
        epilog=(
            "With no command, starts the stdio MCP server.\n"
            "Run 'fortran-mcp COMMAND --help' for command-specific options."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("-V", "--version", action="store_true", help="print the installed version")
    parser.add_argument(
        "command",
        nargs="?",
        choices=("serve", "search", "data", "doctor", "source"),
        help=(
            "serve MCP, search documentation, manage data, check readiness, "
            "or manage reviewed sources"
        ),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    """Run data management commands or start the MCP server."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments in (["--version"], ["-V"]):
        print(diagnostics.server_version())
        return
    if arguments in (["--help"], ["-h"]):
        _help_parser().print_help()
        return
    if arguments and arguments[0] == "data":
        data_cli.main(arguments[1:])
        return
    if arguments and arguments[0] == "doctor":
        diagnostics.main(arguments[1:])
        return
    if arguments and arguments[0] == "source":
        source_cli.main(arguments[1:])
        return
    if arguments and arguments[0] == "search":
        _search(_search_parser().parse_args(arguments[1:]))
        return
    if arguments and arguments[0] == "serve":
        options = _serve_parser().parse_args(arguments[1:])
        from fortran_mcp.server import serve_http

        serve_http(
            host=options.host,
            port=options.port,
            path=options.path,
            allowed_hosts=options.allowed_host,
        )
        return
    if arguments:
        _help_parser().error(f"unknown command: {arguments[0]}")
    from fortran_mcp.server import serve_stdio

    serve_stdio()


if __name__ == "__main__":
    main()
