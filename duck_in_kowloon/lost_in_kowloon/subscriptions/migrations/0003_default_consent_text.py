from django.db import migrations


def create_default_consent_text(apps, schema_editor):
    consent_texts = apps.get_model("subscriptions", "ConsentText").objects.using(
        schema_editor.connection.alias
    )
    if not consent_texts.exists():
        consent_texts.create()


class Migration(migrations.Migration):
    dependencies = [
        ("subscriptions", "0002_consenttext_subscribers_consent_given_at_and_more"),
    ]

    operations = [
        migrations.RunPython(create_default_consent_text, migrations.RunPython.noop),
    ]
