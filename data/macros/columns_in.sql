{# Every column that is really in the views, as [view, column]. #}
{% macro columns_in_views() %}
  {% set found = [] %}
  {% if execute %}
    {% for row in run_query("SELECT table, name FROM system.columns WHERE database = '" ~ target.schema ~ "' ORDER BY table, position").rows %}
      {% do found.append([row[0], row[1]]) %}
    {% endfor %}
  {% endif %}
  {{ return(found) }}
{% endmacro %}

{# Every column that is really in a schema of the lakehouse, as [table, column]. #}
{% macro columns_in_lakehouse(schema) %}
  {% set found = [] %}
  {% if execute %}
    {# The filter on the name matters: the account may not list the other schemas, and asking fails. #}
    {% set tables = run_query("SELECT name FROM system.tables WHERE database = 'lakehouse' AND name LIKE '" ~ schema ~ ".%'"
      ~ " SETTINGS show_data_lake_catalogs_in_system_tables = 1").rows %}
    {% for table in tables %}
      {% for column in run_query("DESCRIBE TABLE lakehouse.`" ~ table[0] ~ "`").rows %}
        {% do found.append([table[0].split(".", 1)[1], column[0]]) %}
      {% endfor %}
    {% endfor %}
  {% endif %}
  {{ return(found) }}
{% endmacro %}

{# A test's query that returns these columns, and no row when there are none. #}
{% macro select_columns(columns) -%}
{%- for table, column in columns %}
SELECT '{{ table }}' AS table_name, '{{ column }}' AS column_name{{ " UNION ALL" if not loop.last }}
{%- else %}
SELECT '' AS table_name, '' AS column_name WHERE FALSE
{%- endfor %}
{%- endmacro %}
