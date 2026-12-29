{# Drops the views that are no longer in the project, so removing a model really hides its table. #}
{% macro drop_removed_views() %}
  {% if execute and flags.WHICH in ["run", "build"] %}
    {% set wanted = [] %}
    {% for node in graph.nodes.values() if node.resource_type == "model" %}
      {% do wanted.append(node.alias) %}
    {% endfor %}
    {% for row in run_query("SELECT name FROM system.tables WHERE database = '" ~ target.schema ~ "'").rows if row["name"] not in wanted %}
      {% do log("Dropping view " ~ row["name"] ~ ", which is no longer in the project", info=true) %}
      {% do run_query("DROP VIEW " ~ target.schema ~ ".`" ~ row["name"] ~ "`") %}
    {% endfor %}
  {% endif %}
{% endmacro %}
