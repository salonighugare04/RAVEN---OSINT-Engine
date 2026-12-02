import json
import time
import re
from typing import Dict, List, Any
from pathlib import Path

from .base_tool import BaseTool


class MaigretWrapper(BaseTool):
    """
    Wrapper for Maigret - Advanced username search with richer data.

    Query Format:
        {
            'username':  str,           # Required
            'timeout': int,            # Optional (default: 30)
            'tags': List[str]          # Optional (filter by tags like 'social', 'dating')
        }
    """

    def __init__(self, output_dir: str = "./data/outputs"):
        super().__init__(container_name="osint_maigret", timeout=120)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def validate_input(self, query: Dict[str, Any]) -> bool:
        """Validate that query has required fields"""
        if 'username' not in query:
            self.logger.error("Missing required field: 'username'")
            return False

        if not isinstance(query['username'], str):
            self.logger.error("Username must be a string")
            return False

        if len(query['username'].strip()) == 0:
            self.logger.error("Username cannot be empty")
            return False

        return True

    def build_command(self, query: Dict[str, Any]) -> str:
        """Build Maigret command"""
        username = query['username'].strip()
        timeout = query.get('timeout', 30)

        # Generate output filename (Maigret creates files in folderoutput)
        timestamp = int(time.time())

        # Store expected filenames (Maigret auto-names them)
        self._username = username
        self._timestamp = timestamp

        # Build command - use folderoutput and json type
        command = (
            f"maigret {username} "
            f"--timeout {timeout} "
            f"--folderoutput /app/outputs "
            f"--json ndjson"
        )

        # Add tag filtering if specified
        if 'tags' in query and query['tags']:
            tags = ','.join(query['tags'])
            command += f" --tags {tags}"

        return command

    def parse_output(
        self,
        raw_output: str,
        query: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Parse Maigret output files"""
        results = []

        try:
            username = query['username'].strip()

            # Maigret creates files like: username_report.txt, username.json, username.html, etc.
            # Look for all possible JSON outputs
            possible_files = [
                self.output_dir / f"{username}.json",
                self.output_dir / f"{username}_report.json",
                self.output_dir / f"maigret_{username}.json"
            ]

            json_file = None
            for f in possible_files:
                if f.exists():
                    json_file = f
                    self.logger.info(f"Found JSON output: {json_file}")
                    break

            # Wait if file doesn't exist yet
            if not json_file:
                self.logger.info("Waiting for Maigret output files...")
                time.sleep(5)

                for f in possible_files:
                    if f.exists():
                        json_file = f
                        break

            if json_file and json_file.exists():
                # Parse JSON (ndjson format - one JSON object per line)
                with open(json_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        if line.strip():
                            try:
                                data = json.loads(line)

                                # Maigret ndjson format
                                if isinstance(data, dict):
                                    results.append({
                                        'platform': data.get('sitename', 'Unknown'),
                                        'username': username,
                                        'found': data.get('status') == 'Claimed',
                                        'url': data.get('url', ''),
                                        'status': data.get('status', 'unknown'),
                                        'http_status': data.get('http_status', 0),
                                        'ids': data.get('ids', {}),
                                        'is_parsed': bool(data.get('ids'))
                                    })
                            except json.JSONDecodeError:
                                continue

                self.logger.info(f"Parsed {len(results)} results from JSON")

            else:
                # Fallback: parse from stdout
                self.logger.warning("No JSON file found, parsing stdout")
                lines = raw_output.split('\n')

                for line in lines:
                    # Look for lines like: [+] Site: URL
                    if line.strip().startswith('[+]'):
                        parts = line.split(':', 1)
                        if len(parts) == 2:
                            site = parts[0].replace('[+]', '').strip()
                            url = parts[1].strip()
                            results.append({
                                'platform': site,
                                'username': username,
                                'found': True,
                                'url': url,
                                'status': 'found',
                                'http_status': 200,
                                'ids': {},
                                'is_parsed': False
                            })

            # List what files actually exist for debugging
            if not results:
                self.logger.error("No results parsed, checking output directory:")
                for f in self.output_dir.iterdir():
                    self.logger.error(f"  Found file: {f.name}")

        except Exception as e:
            self.logger.error(
                f"Error parsing Maigret output: {e}",
                exc_info=True
            )

        return results

    def _build_metadata(
        self,
        results: List[Dict],
        query: Dict
    ) -> Dict[str, Any]:
        """Build metadata for Maigret results"""
        found = [r for r in results if r.get('found', False)]
        parsed = [r for r in found if r.get('is_parsed', False)]

        # Extract any IDs found
        all_ids = {}
        for r in found:
            if r.get('ids'):
                all_ids[r['platform']] = r['ids']

        username = query['username'].strip()

        return {
            'total_platforms_checked': len(results),
            'accounts_found': len(found),
            'accounts_with_parsed_data': len(parsed),
            'extracted_ids': all_ids,
            'output_directory': str(self.output_dir),
            'expected_files': [
                f"{username}.json",
                f"{username}.txt",
                f"{username}.html"
            ]
        }

    def calculate_confidence(
      self,
      results: List[Dict[str, Any]],
      query: Dict[str, Any]
  ) -> float:
      if not results:
          return 0.0

      found = [r for r in results if r.get('found')]
      return min(len(found) / max(len(results), 1), 1.0)
