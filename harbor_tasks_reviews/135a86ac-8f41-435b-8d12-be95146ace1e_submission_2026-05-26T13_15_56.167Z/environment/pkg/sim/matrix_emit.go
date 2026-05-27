package sim

import (
	"strings"
	"fgslice/pkg/fragment"
)

func rowExportWrap() ScenarioRow {
	cfg := fragment.Template{Fields: map[string]string{"svc": "alpha"}}
	inherited := map[string]string{"WRAP_SIG": "ok"}
	out, _ := fragment.EmitBlock(cfg, inherited)
	parity := strings.Contains(string(out), "WRAP_SIG=ok")
	return ScenarioRow{ID: "export_wrap", ExportParity: parity}
}

func rowChildEnv() ScenarioRow {
	cfg := fragment.Template{Fields: map[string]string{"svc": "beta"}}
	inherited := map[string]string{"WRAP_SIG": "child"}
	out, _ := fragment.EmitBlock(cfg, inherited)
	f1 := strings.Contains(string(out), "WRAP_SIG=child")
	f2 := strings.Contains(string(out), "svc=beta")
	return ScenarioRow{ID: "child_env", ExportParity: f1 && f2}
}
