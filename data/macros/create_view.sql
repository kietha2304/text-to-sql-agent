{# Replaces the adapter's own macro, to describe the columns and to say whom the view runs as: the
   account that writes it. The account that reads a view needs no access to the tables behind it. #}
{% macro clickhouse__create_view_as(relation, sql) -%}
CREATE OR REPLACE VIEW {{ relation.include(database=False) }} (
{%- for column in run_query("DESCRIBE TABLE (" ~ sql ~ ")").rows %}
    `{{ column["name"] }}` {{ column["type"] }} COMMENT {{ sql_text(model.columns[column["name"]].description) }}{{ "," if not loop.last }}
{%- endfor %}
)
DEFINER = CURRENT_USER SQL SECURITY DEFINER
AS {{ sql }}
COMMENT {{ sql_text(model.description) }}
{%- endmacro %}

{% macro sql_text(text) -%}
'{{ text | replace("\\", "\\\\") | replace("'", "\\'") }}'
{%- endmacro %}
