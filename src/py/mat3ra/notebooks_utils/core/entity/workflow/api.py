from mat3ra.api_client import APIClient
from mat3ra.api_client.tools.workflow import copy_bank_workflow_by_system_name
from mat3ra.api_client.tools.workflow import get_or_create_workflow as _get_or_create_workflow
from mat3ra.wode import Workflow
from mat3ra.wode.tools.unit import set_execution_unit_input


def get_or_create_workflow(api_client: APIClient, workflow: Workflow, owner_id: str) -> dict:
    """
    `get_or_create_workflow` of mat3ra.api_client.tools, returning the saved workflow as the dict the notebooks read.
    """
    return _get_or_create_workflow(api_client, workflow, owner_id).to_dict()


CUSTOM_SCRIPT_RUNNER = '''import json

with open("material.json", "w") as file:
    json.dump(json.loads(r"""{{ MATERIAL | default({}) | tojson }}"""), file)

with open("user_script.py") as file:
    exec(compile(file.read(), "user_script.py", "exec"))
'''


# The shell twin, rendered as `hello_world.sh`. The user's script is *sourced*, not run in a
# subshell, so `module` stays available - rupy runs the runner the same way.
CUSTOM_SCRIPT_RUNNER_SH = """#!/bin/bash
cat > material.json <<'MATERIAL_JSON_EOF'
{{ MATERIAL | default({}) | tojson }}
MATERIAL_JSON_EOF

. ./user_script.sh
"""


__all__ = [
    "CUSTOM_SCRIPT_RUNNER",
    "CUSTOM_SCRIPT_RUNNER_SH",
    "copy_bank_workflow_by_system_name",
    "get_or_create_workflow",
    "set_execution_unit_input",
]
