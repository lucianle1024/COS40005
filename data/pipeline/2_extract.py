"""
Step 2: Use DuckDB to build a deterministic evidence set from the NDJSON events.
Seeds process-tree expansion with ProcessGuids from Zircolite Sigma detections,
then writes <case_id>_evidence.json in the case directory.

Usage: python 2_extract.py <case_id> <ndjson_path>
    case_id    : scenario directory name, e.g. case_01
    ndjson_path: path to the extracted JSON Lines event file
"""                                                                
import argparse                                                                    
import json                                                                        
import sys       
import os                                                                  
from pathlib import Path                                                           
                                                                                   
import duckdb                                                                      
                                                                                    
                                                                                    
# EventIDs to always keep in full (attack-critical)                                
HIGH_PRIORITY_EVENT_IDS = {                                                        
    1,     # Sysmon: process create                                                
    3,     # Sysmon: network connection                                            
    11,    # Sysmon: file create                                                   
    4624,  # Security: successful logon                                            
    4625,  # Security: failed logon                                                
    4688,  # Security: process create                                              
    4769,  # Security: Kerberos TGS (Kerberoasting)                                
    5140,  # Security: network share access                                        
    5145,  # Security: share object access                                         
    400,   # PowerShell: engine start                                              
    4103,  # PowerShell: module logging                                            
    4104,  # PowerShell: script block                                              
    800,   # PowerShell: pipeline detail                                           
    1102,  # Security: audit log cleared                                           
}                                                                                  
                                                                                    
# EventIDs to include as background noise (deterministic sample)                   
NOISE_EVENT_IDS = {7, 10, 12, 13, 18, 23, 4634, 4656, 4658,                        
                    4663, 4672, 4703, 5156, 5158}                                   
                                                                                    
NOISE_SAMPLE_PER_EVENT_ID = 10  # keep at most this many per noise EventID         
NOISE_SEED = 42                 # reproducibility                                  
                                                                                    
                                                                                    
def load_hits(hits_path: Path) -> list[str]:
    detections = json.loads(hits_path.read_text())
    guids = set()

    for detection in detections:
        for match in detection.get("matches", []):
            event = match.get("event", match)
            guid = event.get("ProcessGuid")
            if guid:
                guids.add(guid)

    print(f"[2_extract] Seed ProcessGuids from Sigma detections: {len(guids)}")
    return list(guids)                                                          
                                                                                    
                                                                                    
def main():                                                                        
    parser = argparse.ArgumentParser()                                             
    parser.add_argument("case_id",     help="e.g. case_01")                        
    parser.add_argument("ndjson_path", help="path to extracted NDJSON file")       
    args = parser.parse_args()                                                     
                                                                                    
    pipeline_dir  = Path(__file__).resolve().parent                                
    repo_root     = pipeline_dir.parents[1]                                        
    case_dir      = repo_root / "data" / "scenarios" / args.case_id                
    work_dir      = Path(os.environ.get("PIPELINE_WORK_DIR", str(case_dir)))
    hits_path     = work_dir / "sigma_detections.json"                              
    output_path   = case_dir / f"{args.case_id}_evidence.json"                     
    ndjson_path   = Path(args.ndjson_path)                                         
                                                                                    
    if not hits_path.exists():                                                     
        sys.exit(f"[ERROR] sigma_detections.json not found — run 1_detect.py first")  
    if not ndjson_path.exists():                                                   
        sys.exit(f"[ERROR] NDJSON not found: {ndjson_path}")                       
                                                                                    
    print(f"[2_extract] case={args.case_id}, input={ndjson_path.name}")            
                                                                                    
    seed_guids = load_hits(hits_path)                                              
                                                                                    
    con = duckdb.connect()                                                         
                                                                                    
    # Load all events into DuckDB                                                  
    con.execute(f"""                                                               
        CREATE TABLE events AS                                                     
        SELECT * FROM read_ndjson_auto('{ndjson_path}', ignore_errors=true)        
    """)                                                                           
                                                                                    
    total = con.execute("SELECT COUNT(*) FROM events").fetchone()[0]               
    print(f"[2_extract] Total events loaded: {total}")                             
                                                                                    
    # --- Priority 1: events whose ProcessGuid or ParentProcessGuid is in hits --- 
    if seed_guids:                                                                 
        placeholders = ", ".join(f"'{g}'" for g in seed_guids)                     
        con.execute(f"""                                                           
            CREATE TABLE hits_tree AS                                              
            SELECT * FROM events                                                   
            WHERE ProcessGuid IN ({placeholders})                                  
                OR ParentProcessGuid IN ({placeholders})                            
        """)                                                                       
    else:                                                                          
        # No chainsaw hits — empty table                                           
        con.execute("CREATE TABLE hits_tree AS SELECT * FROM events WHERE 1=0")    
                                                                                    
    # --- Priority 2: all high-priority EventIDs (attack-critical telemetry) ---   
    high_ids = ", ".join(str(e) for e in HIGH_PRIORITY_EVENT_IDS)                  
    con.execute(f"""                                                               
        CREATE TABLE high_priority AS                                              
        SELECT * FROM events                                                       
        WHERE TRY_CAST(EventID AS INTEGER) IN ({high_ids})                         
    """)                                                                           
                                                                                    
    # --- Priority 3: deterministic noise sample per EventID ---                   
    noise_ids = ", ".join(str(e) for e in NOISE_EVENT_IDS)                         
    con.execute(f"""                                                               
        CREATE TABLE noise AS                                                      
        SELECT * FROM (                                                            
            SELECT *,                                                              
                    ROW_NUMBER() OVER (                                             
                        PARTITION BY TRY_CAST(EventID AS INTEGER)                   
                        ORDER BY "@timestamp", ProcessGuid, ParentProcessGuid                
                    ) AS rn                                                         
            FROM events                                                            
            WHERE TRY_CAST(EventID AS INTEGER) IN ({noise_ids})                    
        ) ranked                                                                   
        WHERE rn <= {NOISE_SAMPLE_PER_EVENT_ID}                                    
    """)                                                                           
                                                                                    
    # --- Union all three sets, deduplicate, sort by time ---                      
    con.execute("""                                                                
        CREATE TABLE evidence AS                                                   
        SELECT * EXCLUDE (rn) FROM (                                               
            SELECT *, 0 AS rn FROM hits_tree                                       
            UNION ALL                                                              
            SELECT *, 0 AS rn FROM high_priority                                   
            UNION ALL                                                              
            SELECT * FROM noise                                                    
        )                                                                          
    """)                                                                           
                                                                                    
    # DuckDB dedup by all columns using DISTINCT + sort                            
    evidence_rows = con.execute("""                                                
        SELECT DISTINCT * FROM evidence                                            
        ORDER BY "@timestamp"                                                      
    """).fetchall()                                                                
                                                                                    
    columns = [d[0] for d in con.execute(                                          
        "SELECT column_name FROM information_schema.columns "                      
        "WHERE table_name='evidence' ORDER BY ordinal_position"                    
    ).fetchall()]                                                                  
                                                                                    
    # Build list of dicts, drop internal rn column if present                      
    records = []                                                                   
    for row in evidence_rows:                                                      
        rec = dict(zip(columns, row))                                              
        rec.pop("rn", None)                                                        
        # Remove None values for cleaner output                                    
        rec = {k: v for k, v in rec.items() if v is not None}                      
        records.append(rec)                                                        
                                                                                    
    output_path.write_text(json.dumps(records, indent=2, default=str))             
    print(f"[2_extract] Done — {len(records)} events → {output_path}")             
                                                                                    
    con.close()                                                                    
                                                                                    
                                                                                    
if __name__ == "__main__":                                                         
    main() 