// components/diagnostics.jsx — Diagnostics panel for testing VS Code, LLM proxy, and agent
// Depends on: React (global), api.js

const { useState, useEffect, useCallback } = React;

function TestResult({ name, status, details, error }) {
  const isSuccess = status === "success" || status === true;
  const isWarning = status === "warning" || status === "degraded";
  
  return (
    <div className={`p-4 rounded-lg border ${isSuccess ? 'bg-emerald-50 border-emerald-200' : isWarning ? 'bg-amber-50 border-amber-200' : 'bg-red-50 border-red-200'}`}>
      <div className="flex items-center justify-between mb-2">
        <h4 className="font-semibold text-sm">{name}</h4>
        <span className={`px-2 py-0.5 rounded text-xs font-medium ${
          isSuccess ? 'bg-emerald-100 text-emerald-800' : 
          isWarning ? 'bg-amber-100 text-amber-800' : 
          'bg-red-100 text-red-800'
        }`}>
          {isSuccess ? 'OK' : isWarning ? 'Warning' : 'Error'}
        </span>
      </div>
      {details && (
        <div className="text-xs text-gray-600 mb-2">
          {typeof details === 'string' ? details : JSON.stringify(details, null, 2)}
        </div>
      )}
      {error && (
        <div className="text-xs text-red-600 font-mono bg-red-100 p-2 rounded">
          {error}
        </div>
      )}
    </div>
  );
}

function DiagnosticsPanel() {
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const API_BASE = window.location.origin;

  const runTests = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE}/tests/status`);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      setResults(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  // Auto-run on mount
  useEffect(() => {
    runTests();
  }, [runTests]);

  const runIndividualTest = async (testType) => {
    try {
      const response = await fetch(`${API_BASE}/tests/${testType}`);
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return await response.json();
    } catch (err) {
      return { error: err.message };
    }
  };

  const renderVSCodeTest = () => {
    if (!results?.tests) return null;
    const test = results.tests.find(t => t.service === "vscode");
    if (!test) return null;
    
    return (
      <TestResult
        name="VS Code Web"
        status={test.reachable ? "success" : "error"}
        details={
          <div>
            <p><strong>URL:</strong> {test.url}</p>
            <p><strong>Hasło skonfigurowane:</strong> {test.password_configured ? "Tak" : "Nie"}</p>
            {test.details?.status_code && <p><strong>Status:</strong> {test.details.status_code}</p>}
            {test.details?.has_login_form && <p><strong>Formularz logowania:</strong> Dostępny</p>}
          </div>
        }
        error={test.details?.error}
      />
    );
  };

  const renderProxyTest = () => {
    if (!results?.tests) return null;
    const test = results.tests.find(t => t.service === "llm_proxy");
    if (!test) return null;
    
    return (
      <TestResult
        name="LLM Proxy"
        status={test.reachable ? "success" : "error"}
        details={
          <div>
            <p><strong>URL:</strong> {test.url}</p>
            <p><strong>Modele dostępne:</strong> {test.models_available}</p>
            {test.details?.health && <p><strong>Wersja:</strong> {test.details.health?.version}</p>}
            {test.details?.aliases && test.details.aliases.length > 0 && (
              <p><strong>Aliasy:</strong> {test.details.aliases.map(a => a.id).join(", ")}</p>
            )}
          </div>
        }
        error={test.details?.error}
      />
    );
  };

  const renderRooTest = () => {
    if (!results?.tests) return null;
    const test = results.tests.find(t => t.service === "roo_cline");
    if (!test) return null;
    
    const isConfigured = test.configured && test.api_provider === "openai";
    
    return (
      <TestResult
        name="Roo Code (Konfiguracja)"
        status={isConfigured ? "success" : test.settings_file_exists ? "warning" : "error"}
        details={
          <div>
            <p><strong>Plik settings.json:</strong> {test.settings_file_exists ? "Istnieje" : "Brak"}</p>
            {test.api_provider && <p><strong>API Provider:</strong> {test.api_provider}</p>}
            {test.base_url && <p><strong>Base URL:</strong> {test.base_url}</p>}
            {test.details?.model_id && <p><strong>Model:</strong> {test.details.model_id}</p>}
            {test.details?.custom_modes_count > 0 && <p><strong>Custom modes:</strong> {test.details.custom_modes_count}</p>}
          </div>
        }
        error={test.details?.error}
      />
    );
  };

  const renderAgentTest = () => {
    if (!results?.tests) return null;
    const test = results.tests.find(t => t.service === "agent_test");
    if (!test) return null;
    
    const skipped = test.details?.skipped;
    
    return (
      <TestResult
        name="Test Agenta (LLM)"
        status={skipped ? "warning" : test.success ? "success" : "error"}
        details={
          <div>
            {skipped ? (
              <p>{skipped}</p>
            ) : (
              <>
                <p><strong>Czas odpowiedzi:</strong> {test.response_time_ms}ms</p>
                {test.details?.response && <p><strong>Odpowiedź:</strong> {test.details.response}</p>}
                {test.details?.model_used && <p><strong>Model użyty:</strong> {test.details.model_used}</p>}
              </>
            )}
          </div>
        }
        error={test.details?.error}
      />
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-900">Testy Diagnostyczne</h2>
        <button
          onClick={runTests}
          disabled={loading}
          className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm font-medium hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
        >
          {loading && <span className="animate-spin">⟳</span>}
          {loading ? 'Testowanie...' : 'Uruchom testy'}
        </button>
      </div>

      {error && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
          <p className="text-red-800 text-sm">Błąd podczas testowania: {error}</p>
        </div>
      )}

      {results && (
        <div className="mb-4">
          <div className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium ${
            results.overall_status === 'healthy' 
              ? 'bg-emerald-100 text-emerald-800' 
              : 'bg-amber-100 text-amber-800'
          }`}>
            Status ogólny: {results.overall_status === 'healthy' ? 'Wszystko OK' : 'Wymaga uwagi'}
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {renderVSCodeTest()}
        {renderProxyTest()}
        {renderRooTest()}
        {renderAgentTest()}
      </div>

      {results && (
        <div className="mt-6 p-4 bg-gray-50 rounded-lg">
          <h3 className="text-sm font-semibold text-gray-700 mb-2">Dane dostępowe:</h3>
          <div className="text-xs font-mono space-y-1 text-gray-600">
            <p><strong>VS Code:</strong> http://localhost:8080 (hasło: proxym-vscode)</p>
            <p><strong>Proxy API:</strong> http://localhost:5001</p>
            <p><strong>Dashboard:</strong> {API_BASE}/dashboard-ui</p>
          </div>
        </div>
      )}
    </div>
  );
}

// Export for panel.jsx
window.DiagnosticsPanel = DiagnosticsPanel;
