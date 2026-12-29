{# The query of a view: the columns listed in its YAML file, from the gold table of the same name.
   A column that is not listed there is not in the view. ClickHouse calls the table gold.dim_shops of
   the lakehouse lakehouse.`gold.dim_shops`. #}
{% macro select_from_gold() -%}
  {%- set gold = source('gold', model.name) -%}
  {%- if execute and not model.columns -%}
    {{ exceptions.raise_compiler_error(model.name ~ " lists no columns in its YAML file") }}
  {%- endif -%}
SELECT
{%- for name in model.columns %}
    `{{ name }}`{{ "," if not loop.last }}
{%- endfor %}
FROM lakehouse.`{{ gold.schema }}.{{ gold.identifier }}`
{%- endmacro %}
