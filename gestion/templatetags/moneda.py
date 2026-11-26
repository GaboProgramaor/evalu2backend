from django import template
register = template.Library()
@register.filter
def clp(valor):
    return '$' + format(int(valor), ',').replace(',', '.') + ' CLP'
