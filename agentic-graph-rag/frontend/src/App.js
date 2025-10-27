
import React, { useState, useEffect } from "react";
import CytoscapeComponent from "react-cytoscapejs";

const API_URL = "http://localhost:8000"; // Adjust if backend runs elsewhere

function App() {
  const [elements, setElements] = useState([]);
  const [nodeLabel, setNodeLabel] = useState("");
  const [versions, setVersions] = useState([]);
  const [selectedVersion, setSelectedVersion] = useState(null);
  const [currentVersion, setCurrentVersion] = useState(null);
  const [schemaSuggestion, setSchemaSuggestion] = useState("");
  const [mergeSuggestion, setMergeSuggestion] = useState("");
  const [relationExplanation, setRelationExplanation] = useState("");
  const [mergeTypes, setMergeTypes] = useState({ type1: "", type2: "" });
  const [relationToExplain, setRelationToExplain] = useState("");
  // LLM-powered schema induction
  const induceSchema = async () => {
    const corpus = prompt("Paste corpus for schema induction:");
    if (!corpus) return;
    setSchemaSuggestion("Loading...");
    const res = await fetch(`${API_URL}/schema_induction`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: corpus })
    });
    const data = await res.json();
    setSchemaSuggestion(data.schema);
  };

  // LLM-powered suggest_merge
  const suggestMerge = async () => {
    setMergeSuggestion("Loading...");
    const res = await fetch(`${API_URL}/suggest_merge`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ type1: mergeTypes.type1, type2: mergeTypes.type2 })
    });
    const data = await res.json();
    setMergeSuggestion(data.suggestion);
  };

  // LLM-powered explain_relation
  const explainRelation = async () => {
    setRelationExplanation("Loading...");
    const res = await fetch(`${API_URL}/explain_relation`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ relation: relationToExplain })
    });
    const data = await res.json();
    setRelationExplanation(data.explanation);
  };

  // Fetch ontology and version info from backend
  const fetchOntology = async (version = null) => {
    let data;
    if (version) {
      const res = await fetch(`${API_URL}/ontology/version/${version}`);
      data = (await res.json()).ontology;
    } else {
      const res = await fetch(`${API_URL}/ontology`);
      data = await res.json();
    }
    const nodes = data.nodes.map(n => ({ data: { id: n.id, label: n.label } }));
    const edges = data.edges.map(e => ({ data: { source: e.source, target: e.target, label: e.label } }));
    setElements([...nodes, ...edges]);
  };

  const fetchVersions = async () => {
    const res = await fetch(`${API_URL}/ontology/versions`);
    const v = await res.json();
    setVersions(v);
    if (v.length > 0) setCurrentVersion(v[v.length - 1].version);
  };

  useEffect(() => {
    fetchOntology();
    fetchVersions();
  }, []);

  // Add a node via API
  const addNode = async () => {
    const id = nodeLabel.toLowerCase().replace(/\s+/g, "_");
    await fetch(`${API_URL}/ontology/node`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id, label: nodeLabel })
    });
    setNodeLabel("");
    await fetchOntology();
    await fetchVersions();
  };

  // View a specific version
  const viewVersion = async (version) => {
    setSelectedVersion(version);
    await fetchOntology(version);
  };

  // Roll back to a version
  const rollbackVersion = async (version) => {
    await fetch(`${API_URL}/ontology/rollback/${version}`, { method: "POST" });
    setSelectedVersion(null);
    await fetchOntology();
    await fetchVersions();
  };

  return (
    <div>
      <h1>Ontology Editor</h1>
      <div style={{ marginBottom: 16 }}>
        <button onClick={induceSchema}>LLM: Induce Schema from Corpus</button>
        {schemaSuggestion && <pre style={{ background: "#f0f0f0", padding: 8 }}>{schemaSuggestion}</pre>}
      </div>
      <div style={{ marginBottom: 16 }}>
        <input
          value={mergeTypes.type1}
          onChange={e => setMergeTypes({ ...mergeTypes, type1: e.target.value })}
          placeholder="Type 1"
        />
        <input
          value={mergeTypes.type2}
          onChange={e => setMergeTypes({ ...mergeTypes, type2: e.target.value })}
          placeholder="Type 2"
        />
        <button onClick={suggestMerge} disabled={!mergeTypes.type1 || !mergeTypes.type2}>LLM: Suggest Merge</button>
        {mergeSuggestion && <pre style={{ background: "#f0f0f0", padding: 8 }}>{mergeSuggestion}</pre>}
      </div>
      <div style={{ marginBottom: 16 }}>
        <input
          value={relationToExplain}
          onChange={e => setRelationToExplain(e.target.value)}
          placeholder="Relation to explain"
        />
        <button onClick={explainRelation} disabled={!relationToExplain}>LLM: Explain Relation</button>
        {relationExplanation && <pre style={{ background: "#f0f0f0", padding: 8 }}>{relationExplanation}</pre>}
      </div>
        <input
          value={nodeLabel}
          onChange={e => setNodeLabel(e.target.value)}
          placeholder="Node label"
        />
        <button onClick={addNode} disabled={!nodeLabel}>Add Node</button>
      </div>
      <div style={{ marginBottom: 16 }}>
        <b>Current Version:</b> {currentVersion}
        {selectedVersion && (
          <span style={{ marginLeft: 16 }}>
            <b>Viewing Version:</b> {selectedVersion}
            <button style={{ marginLeft: 8 }} onClick={() => rollbackVersion(selectedVersion)}>Rollback to this</button>
            <button style={{ marginLeft: 8 }} onClick={() => { setSelectedVersion(null); fetchOntology(); }}>Back to Latest</button>
          </span>
        )}
      </div>
      <div style={{ marginBottom: 16 }}>
        <b>Version History:</b>
        <ul>
          {versions.map(v => (
            <li key={v.version}>
              <button onClick={() => viewVersion(v.version)} disabled={selectedVersion === v.version}>
                View v{v.version} ({v.timestamp})
              </button>
            </li>
          ))}
        </ul>
      </div>
      <CytoscapeComponent elements={elements} style={{ width: "600px", height: "400px" }} />
    </div>
  );
}

export default App;
