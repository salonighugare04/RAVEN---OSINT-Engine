#!/usr/bin/env python3
"""
RAVEN OSINT CLI
Usage: 
    raven search --username <username> [--email <email>] [--mode <mode>]
    raven report <report_id>
    raven list
"""

import click
import sys
from pathlib import Path

from orchestrator.state import create_initial_state
from orchestrator. schemas.user_input import UserInput, SearchMode
from orchestrator. graph import compile_raven_graph


@click.group()
def cli():
    """RAVEN - Reconnaissance and Verification Engine for Network Intelligence"""
    pass


@cli. command()
@click.option('--username', '-u', help='Target username')
@click.option('--email', '-e', help='Target email')
@click.option('--phone', '-p', help='Target phone number')
@click.option('--mode', '-m', 
              type=click.Choice(['fast', 'balanced', 'deep'], case_sensitive=False),
              default='balanced',
              help='Search mode (default: balanced)')
@click.option('--timeout', '-t', type=int, default=120, help='Timeout per tool (seconds)')
@click.option('--max-parallel', type=int, default=3, help='Max parallel tools')
@click.option('--format', '-f', 
              type=click.Choice(['text', 'json', 'both']),
              default='both',
              help='Report format')
def search(username, email, phone, mode, timeout, max_parallel, format):
    """Execute OSINT search"""
    
    if not username and not email and not phone:
        click.echo(" Error: Must provide at least one identifier (username, email, or phone)")
        sys.exit(1)
    
    click.echo("=" * 80)
    click.echo(" RAVEN OSINT SEARCH")
    click.echo("=" * 80)
    
    # Parse mode
    mode_map = {
        'fast': SearchMode.FAST,
        'balanced': SearchMode.BALANCED,
        'deep': SearchMode. DEEP
    }
    search_mode = mode_map[mode.lower()]
    
    # Parse format
    if format == 'both':
        report_format = ['text', 'json']
    else:
        report_format = [format]
    
    # Create input
    user_input = UserInput(
        username=username,
        email=email,
        phone=phone,
        mode=search_mode,
        timeout=timeout,
        max_parallel=max_parallel,
        report_format=report_format
    )
    
    click.echo(f"\n Search Parameters:")
    if username:
        click.echo(f" Username: {username}")
    if email:
        click.echo(f" Email: {email}")
    if phone:
        click.echo(f" Phone: {phone}")
    click.echo(f" Mode: {mode.upper()}")
    click.echo(f" Timeout: {timeout}s per tool")
    
    click.echo(f"\n Initializing RAVEN...")
    
    try:
        # Initialize and compile
        initial_state = create_initial_state(user_input)
        app = compile_raven_graph()
        
        click.echo(" Graph compiled")
        click.echo(f"\n Executing search (this may take several minutes)...\n")
        
        # Execute
        with click.progressbar(length=100, label='Progress') as bar:
            final_state = app.invoke(initial_state)
            bar.update(100)
        
        # Extract results
        profile = final_state.get("unified_profile")
        final_report = final_state.get("final_report")
        
        click.echo("\n" + "=" * 80)
        click.echo(" SEARCH COMPLETE")
        click.echo("=" * 80)
        
        if profile:
            click.echo(f"\n Results:")
            click.echo(f" Platforms Found: {profile.platform_count}")
            click.echo(f" Confidence: {profile.overall_confidence:.0%}")
            
            if profile.email_confirmed:
                click.echo(f" Email Verified: Yes")
            
            if profile.gaia_id:
                click.echo(f" Google Gaia ID: {profile.gaia_id}")
        
        if final_report: 
            click.echo(f"\n Report:")
            click.echo(f" Report ID: {final_report.report_id}")
            click.echo(f" Location: data/outputs/{final_report.report_id}. txt")
            
            # Show report preview
            click.echo(f"\n Report Preview:")
            click.echo("-" * 80)
            report_text = final_report.to_text()
            # Show first 20 lines
            for line in report_text.split('\n')[:20]:
                click. echo(line)
            click.echo("...")
            click.echo(f"\nFull report: data/outputs/{final_report.report_id}.txt")
        
    except KeyboardInterrupt:
        click. echo("\n\n Search interrupted by user")
        sys.exit(1)
    except Exception as e:
        click.echo(f"\n Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


@cli.command()
@click.argument('report_id')
def report(report_id):
    """View existing report"""
    report_path = Path(f"data/outputs/{report_id}.txt")
    
    if not report_path.exists():
        click.echo(f" Report not found: {report_id}")
        sys.exit(1)
    
    with open(report_path, 'r') as f:
        click.echo(f. read())


@cli.command()
def list():
    """List all reports"""
    output_dir = Path("data/outputs")
    
    if not output_dir.exists():
        click.echo("No reports found")
        return
    
    reports = list(output_dir.glob("*. txt"))
    
    if not reports:
        click.echo("No reports found")
        return
    
    click. echo("=" * 80)
    click.echo("RAVEN REPORTS")
    click.echo("=" * 80)
    
    for report in sorted(reports, reverse=True):
        click.echo(f" • {report.stem}")


if __name__ == '__main__':
    cli()