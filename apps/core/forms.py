from django.forms.renderers import TemplatesSetting


class SiteFormRenderer(TemplatesSetting):
    """All Django and allauth forms render with the site's own field markup (templates/forms/)."""

    form_template_name = "forms/form.html"
    field_template_name = "forms/field.html"
