{# Replaces the adapter's own macro, to write through the Spark catalog internal_mcp_writer.
   It opens the lakehouse with an account that can change the views in internal_mcp and nothing else. #}
{% macro spark__create_view_as(relation, sql) -%}
CREATE OR REPLACE VIEW internal_mcp_writer.{{ relation }} (
{%- for column in model.columns.values() %}
    `{{ column.name }}` COMMENT {{ sql_text(column.description) }}{{ "," if not loop.last }}
{%- endfor %}
)
COMMENT {{ sql_text(model.description) }}
AS {{ sql }}
{%- endmacro %}

{% macro sql_text(text) -%}
'{{ text | replace("\\", "\\\\") | replace("'", "\\'") }}'
{%- endmacro %}
