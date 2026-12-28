{# Every column that is really in a schema of the lakehouse, as [table, column]. `kind` is TABLES or VIEWS. #}
{% macro columns_in(schema, kind) %}
  {% set found = [] %}
  {% if execute %}
    {% for row in run_query("SHOW " ~ kind ~ " IN lakehouse." ~ schema).rows %}
      {# DESCRIBE lists the columns first. What follows them starts with an empty name or a #. #}
      {% set columns = namespace(ended=false) %}
      {% for line in run_query("DESCRIBE TABLE lakehouse." ~ schema ~ ".`" ~ row[1] ~ "`").rows %}
        {% if not line[0] or line[0].startswith("#") %}{% set columns.ended = true %}{% endif %}
        {% if not columns.ended %}{% do found.append([row[1], line[0]]) %}{% endif %}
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
