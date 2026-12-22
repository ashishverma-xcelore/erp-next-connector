"""bench --site <site> exei-connect --code EXEI-XXXX-XXXX"""
import click
import frappe
from frappe.commands import pass_context


@click.command("exei-connect")
@click.option("--code", required=True, help="Pairing code from the Exei dashboard, like EXEI-7K2M-9QXD")
@click.option("--url", default=None, help="Exei URL (default: the saved one, else https://api.exei.ai)")
@click.option("--since", default=None, help="Import history from this date, YYYY-MM-DD")
@pass_context
def exei_connect(context, code, url, since):
    """Create the API user and keys and pair this site with Exei."""
    from exei_connector.pairing import pair

    site = context.sites[0] if context.sites else None
    if not site:
        raise click.UsageError("Pass --site <site>")
    frappe.init(site)
    frappe.connect()
    try:
        frappe.set_user("Administrator")
        result = pair(code, url, since)
        click.echo(f"Connected as {result['connection_id']}; Exei is importing {result['importing']} kinds of documents.")
    except Exception as exc:  # noqa: BLE001
        raise click.ClickException(str(exc)) from exc
    finally:
        frappe.destroy()


commands = [exei_connect]
