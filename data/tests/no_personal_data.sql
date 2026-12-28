-- Fails when a view has a column whose name suggests personal data.
{% set personal = 'e_?mail|phone|mobile|full_name|first_name|last_name|user_?name|address|birth|passw|bank|iban|card_number|tracking_number|holder|national_id|passport|latitude|longitude' %}
{% set harmless = [] %} {# Is a column harmless? Add its name here. #}
{% set views = columns_in(target.schema, 'VIEWS') %}
{% if execute and not views %}
  {{ exceptions.raise_compiler_error("There are no views to check in " ~ target.schema) }}
{% endif %}
{% set suspects = [] %}
{% for table, column in views if column not in harmless and modules.re.search(personal, column | lower) %}
  {% do suspects.append([table, column]) %}
{% endfor %}
{{ select_columns(suspects) }}
