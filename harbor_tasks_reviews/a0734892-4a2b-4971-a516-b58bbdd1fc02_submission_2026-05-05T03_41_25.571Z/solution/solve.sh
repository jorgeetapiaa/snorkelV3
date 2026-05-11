#!/bin/bash
set -euo pipefail
cd /app
python3 <<'PY'
from pathlib import Path
p=Path('src/cli.rs')
s=p.read_text()
s=s.replace('use anyhow::Result;','use anyhow::Result;\nuse serde::Serialize;\nuse sha2::{Digest, Sha256};\nuse std::collections::HashMap;')
s=s.replace('    pub fast_text_metrics: bool,\n}', '    pub fast_text_metrics: bool,\n\n    /// Write markdown render manifest JSON\n    #[arg(long = "manifest")]\n    pub manifest: Option<PathBuf>,\n\n    /// Directory for content-addressed markdown render cache\n    #[arg(long = "cacheDir")]\n    pub cache_dir: Option<PathBuf>,\n}')
s=s.replace('let diagrams = if is_markdown {\n        extract_mermaid_blocks(&input)\n    } else {\n        vec![input]\n    };', 'if is_markdown && (args.manifest.is_some() || args.cache_dir.is_some()) {\n        return run_markdown_manifest(&args, &base_config, &input);\n    }\n\n    let diagrams = if is_markdown {\n        extract_mermaid_blocks(&input)\n    } else {\n        vec![input]\n    };')
insert = r'''
#[derive(Clone, Debug)]
struct MermaidBlock { index: usize, id: Option<String>, heading: Option<String>, line_start: usize, line_end: usize, fence_type: String, diagram: String, slug: String }

#[derive(Serialize)]
struct ManifestSummary { cached: usize, errors: usize, rendered: usize, total: usize }
#[derive(Serialize)]
struct ManifestDiagram { index: usize, id: Option<String>, heading: Option<String>, line_start: usize, line_end: usize, fence_type: String, slug: String, cache_key: String, output_path: String, layout_path: Option<String>, status: String, error: Option<String> }
#[derive(Serialize)]
struct Manifest { version: u8, source_path: String, renderer_version: String, config_hash: String, output_format: String, summary: ManifestSummary, diagrams: Vec<ManifestDiagram> }

fn run_markdown_manifest(args: &Args, base_config: &Config, input: &str) -> Result<()> {
    let manifest_path = args.manifest.as_ref().ok_or_else(|| anyhow::anyhow!("--manifest is required with --cacheDir"))?;
    let cache_dir = args.cache_dir.as_ref().ok_or_else(|| anyhow::anyhow!("--cacheDir is required with --manifest"))?;
    std::fs::create_dir_all(cache_dir)?;
    let blocks = extract_mermaid_block_records(input);
    if blocks.is_empty() { return Err(anyhow::anyhow!("No Mermaid diagrams found in input")); }
    let outputs = resolve_multi_outputs(args.output.as_deref(), args.output_format, blocks.len())?;
    let layout_outputs = if args.dump_layout.is_some() { Some(resolve_layout_outputs(args.dump_layout.as_deref(), blocks.len())?) } else { None };
    let mut records = Vec::new(); let mut rendered=0usize; let mut cached=0usize; let mut errors=0usize;
    for (idx, block) in blocks.iter().enumerate() {
        let out = &outputs[idx];
        if let Some(parent)=out.parent(){ std::fs::create_dir_all(parent)?; }
        let layout_path = layout_outputs.as_ref().and_then(|v| v.get(idx)).cloned();
        if let Some(lp)=layout_path.as_ref().and_then(|p| p.parent()){ std::fs::create_dir_all(lp)?; }
        let parsed = parse_mermaid(&block.diagram);
        let mut status="rendered".to_string(); let mut err=None;
        let mut config = base_config.clone();
        let key = match parsed {
            Ok(parsed) => {
                if let Some(init_cfg)=parsed.init_config.clone(){ config=merge_init_config(config, init_cfg); }
                let key = cache_key(&block.diagram, &config, args);
                let cache_out = cache_dir.join(format!("{}.{}", key, ext_for(args.output_format)));
                let cache_layout = cache_dir.join(format!("{}.layout.json", key));
                if cache_out.exists() && (layout_path.is_none() || cache_layout.exists()) {
                    std::fs::copy(&cache_out, out)?; if let Some(lp)=layout_path.as_ref(){ std::fs::copy(&cache_layout, lp)?; } cached+=1; status="cached".to_string();
                } else {
                    let (layout, _) = compute_layout_with_metrics(&parsed.graph, &config.theme, &config.layout);
                    if let Some(lp)=layout_path.as_ref(){ write_layout_dump(lp, &layout, &parsed.graph)?; std::fs::copy(lp, &cache_layout)?; }
                    let svg = render_svg_with_dimensions(&layout,&config.theme,&config.layout,Some((config.render.width,config.render.height)));
                    match args.output_format { OutputFormat::Svg => write_output_svg(&svg, Some(out))?,
                        #[cfg(feature="png")] OutputFormat::Png => write_output_png(&svg, out, &config.render, &config.theme)?,
                        #[cfg(not(feature="png"))] OutputFormat::Png => return Err(anyhow::anyhow!("PNG output requires the 'png' feature. Rebuild with: cargo build --features png")), }
                    std::fs::copy(out, &cache_out)?; rendered+=1;
                }
                key
            }
            Err(e) => { errors+=1; err=Some(e.to_string()); cache_key(&block.diagram, &config, args) }
        };
        records.push(ManifestDiagram{index:block.index,id:block.id.clone(),heading:block.heading.clone(),line_start:block.line_start,line_end:block.line_end,fence_type:block.fence_type.clone(),slug:block.slug.clone(),cache_key:key,output_path:out.to_string_lossy().to_string(),layout_path:layout_path.map(|p|p.to_string_lossy().to_string()),status,error:err});
    }
    let cfg_hash = hash_hex(&format!("{:?}", base_config).as_bytes());
    let manifest=Manifest{version:1,source_path:args.input.as_ref().map(|p|p.to_string_lossy().to_string()).unwrap_or_else(||"-".into()),renderer_version:env!("CARGO_PKG_VERSION").into(),config_hash:cfg_hash,output_format:ext_for(args.output_format).into(),summary:ManifestSummary{cached,errors,rendered,total:records.len()},diagrams:records};
    if let Some(parent)=manifest_path.parent(){ std::fs::create_dir_all(parent)?; }
    std::fs::write(manifest_path, serde_json::to_string(&manifest)?)?;
    if errors>0 { return Err(anyhow::anyhow!("{} Mermaid diagrams failed", errors)); }
    Ok(())
}
fn ext_for(f: OutputFormat)->&'static str { match f { OutputFormat::Svg=>"svg", OutputFormat::Png=>"png" } }
fn hash_hex(bytes:&[u8])->String{ let mut h=Sha256::new(); h.update(bytes); format!("{:x}", h.finalize()) }
fn cache_key(diagram:&str, config:&Config, args:&Args)->String{ let v=serde_json::json!({"diagram":diagram,"config":format!("{:?}", config),"format":ext_for(args.output_format),"version":env!("CARGO_PKG_VERSION"),"width":args.width,"height":args.height,"aspect":args.preferred_aspect_ratio,"node":args.node_spacing,"rank":args.rank_spacing,"fast":args.fast_text_metrics}); hash_hex(serde_json::to_string(&v).unwrap().as_bytes()) }
fn slugify(s:&str)->String{ let mut out=String::new(); let mut dash=false; for c in s.chars(){ if c.is_ascii_alphanumeric(){ out.push(c.to_ascii_lowercase()); dash=false; } else if !dash { out.push('-'); dash=true; } } out.trim_matches('-').to_string() }
fn extract_id(info:&str)->Option<String>{ let a=info.find("{#")?+2; let b=info[a..].find('}')?+a; Some(info[a..b].to_string()) }
fn heading_text(line:&str)->Option<String>{ let t=line.trim_start(); let n=t.chars().take_while(|c|*c=='#').count(); if (1..=6).contains(&n) && t.chars().nth(n)==Some(' ') { Some(t[n+1..].trim().to_string()) } else { None } }
fn extract_mermaid_block_records(input:&str)->Vec<MermaidBlock>{ let mut out=Vec::new(); let mut heading=None; let mut in_block=false; let mut fence=String::new(); let mut ftype=String::new(); let mut info=String::new(); let mut start=0usize; let mut body=Vec::new(); let mut used:HashMap<String,usize>=HashMap::new(); for (i,line) in input.lines().enumerate(){ let ln=i+1; let trimmed=line.trim(); if !in_block { if let Some(h)=heading_text(line){ heading=Some(h); } if let Some((f,t,inf))=detect_mermaid_fence_info(trimmed){ in_block=true; fence=f; ftype=t; info=inf; start=ln; body.clear(); } } else if is_fence_end(trimmed,&fence){ let id=extract_id(&info); let base=id.clone().or_else(||heading.clone()).unwrap_or_else(||format!("diagram-{}", out.len()+1)); let mut slug=slugify(&base); if slug.is_empty(){slug=format!("diagram-{}", out.len()+1)}; let count=used.entry(slug.clone()).or_insert(0); *count+=1; if *count>1 { slug=format!("{}-{}", slug, *count); } out.push(MermaidBlock{index:out.len(),id,heading:heading.clone(),line_start:start,line_end:ln,fence_type:ftype.clone(),diagram:body.join("\n"),slug}); in_block=false; } else { body.push(line.to_string()); } } out }
fn detect_mermaid_fence_info(line:&str)->Option<(String,String,String)>{ for (ch,f,t) in [('`',"```","backtick"),('~',"~~~","tilde"),(':',":::","colon")] { if line.starts_with(f){ let rest=line.trim_start_matches(ch).trim(); if rest.starts_with("mermaid"){ return Some((f.to_string(),t.to_string(),rest[7..].trim().to_string())); } } } None }
'''
s=s.replace('\nfn resolve_multi_outputs(', insert+'\nfn resolve_multi_outputs(')
# add tests
s=s.replace('    fn extracts_mermaid_blocks() {', '    fn manifest_records_include_metadata() {\n        let input = "# Top\\n\\n```mermaid {#dup}\\nflowchart LR\\n A-->B\\n```\\n## Other\\n~~~ mermaid\\nsequenceDiagram\\n A->>B: hi\\n~~~\\n::: mermaid {#dup}\\nflowchart TD\\n X-->Y\\n:::";\n        let blocks = extract_mermaid_block_records(input);\n        assert_eq!(blocks.len(), 3);\n        assert_eq!(blocks[0].fence_type, "backtick");\n        assert_eq!(blocks[1].fence_type, "tilde");\n        assert_eq!(blocks[2].fence_type, "colon");\n        assert_eq!(blocks[0].id.as_deref(), Some("dup"));\n        assert_eq!(blocks[0].heading.as_deref(), Some("Top"));\n        assert_eq!(blocks[1].heading.as_deref(), Some("Other"));\n        assert_ne!(blocks[0].slug, blocks[2].slug);\n        assert_eq!(blocks[0].line_start, 3);\n        assert!(blocks[0].line_end > blocks[0].line_start);\n    }\n\n    #[test]\n    fn cache_key_changes_with_config() {\n        let args = Args { input: None, output: None, output_format: OutputFormat::Svg, config: None, width: 1200.0, height: 800.0, preferred_aspect_ratio: None, node_spacing: None, rank_spacing: None, dump_layout: None, timing: false, fast_text_metrics: false, manifest: None, cache_dir: None };\n        let mut args2 = Args { width: 900.0, ..args };\n        let c = Config::default();\n        assert_ne!(cache_key("flowchart LR\\nA-->B", &c, &args2), cache_key("flowchart LR\\nA-->B", &c, &Args { input: None, output: None, output_format: OutputFormat::Svg, config: None, width: 1200.0, height: 800.0, preferred_aspect_ratio: None, node_spacing: None, rank_spacing: None, dump_layout: None, timing: false, fast_text_metrics: false, manifest: None, cache_dir: None }));\n    }\n\n    #[test]\n    fn extracts_mermaid_blocks() {')
p.write_text(s)
PY
