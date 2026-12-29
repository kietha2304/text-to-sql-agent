-- Warns about gold tables and columns that are neither offered nor listed as hidden, which is
-- what a new one looks like. Offer it in the YAML file of its view, or add it to `hidden_columns`.
{{ config(severity='warn') }}
{% set decided = [] %}
{% if execute %}
  {% for node in graph.nodes.values() if node.resource_type == 'model' %}
    {% for name in (node.columns.keys() | list) + (node.config.meta.get('hidden_columns', {}).keys() | list) %}
      {% do decided.append(node.name ~ '.' ~ name) %}
    {% endfor %}
  {% endfor %}
  {% for table in graph.sources.values() if table.config.meta.get('hidden') %}
    {% do decided.append(table.name ~ '.*') %}
  {% endfor %}
{% endif %}
{% set undecided = [] %}
{% for table, column in columns_in_lakehouse('gold') if table ~ '.' ~ column not in decided and table ~ '.*' not in decided %}
  {% do undecided.append([table, column]) %}
{% endfor %}
{{ select_columns(undecided) }}
