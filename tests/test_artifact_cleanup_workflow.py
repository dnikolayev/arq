from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_artifacts_expire_and_cleanup_respects_consumer_lifecycle():
    ci = (ROOT / '.github/workflows/ci.yml').read_text()
    assert ci.count('actions/upload-artifact@') == ci.count('retention-days: 1')

    cleanup = (ROOT / '.github/workflows/artifact-cleanup.yml').read_text()
    assert 'workflows: [CI]' in cleanup
    assert 'types: [completed]' in cleanup
    assert "workflow_run.conclusion == 'success'" in cleanup
    assert '/actions/runs/${RUN_ID}/artifacts?per_page=100' in cleanup
    assert cleanup.count('ids_file="$(mktemp)"') == 3
    assert cleanup.count("trap 'rm -f \"${ids_file}\"' EXIT") == 3
    assert "--jq '.artifacts[].id' >\"${ids_file}\"" in cleanup

    closed = cleanup.split('  delete-closed-pr-artifacts:', maxsplit=1)[1]
    assert '.workflow_run.head_branch == $head_ref' in closed
    assert '@tsv\' >"${ids_file}"' in closed
    assert 'if [ "${status}" = "completed" ]' in closed

    stale = cleanup.split('  delete-stale-artifacts:', maxsplit=1)[1]
    assert '1 day ago' in stale
    assert '.expired == false and .created_at < $cutoff' in stale
    assert '.id\' >"${ids_file}"' in stale
    assert '.workflow_run.id' not in stale
    assert '/actions/runs/${run_id}' not in stale
