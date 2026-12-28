import { useState } from "react";
import { api } from "./api";

export function Connection({
  connected,
  disabled,
  onConnected,
  onDisconnected,
}: {
  connected: boolean;
  disabled: boolean;
  onConnected: () => Promise<void>;
  onDisconnected: () => void;
}) {
  const [key, setKey] = useState("");
  const [provider, setProvider] = useState("OpenRouter");
  const [baseUrl, setBaseUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function connect(event: React.FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api("/connection", { api_key: key, provider, base_url: baseUrl || undefined });
      setKey("");
      await onConnected();
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Could not connect. Check your API key.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <section
      className={`connection-panel ${connected ? "connected" : ""}`}
      aria-label="API connection"
    >
      {connected ? (
        <>
          <div>
              <strong>
              <span className="connected-dot" />
              Connected to your AI provider
            </strong>
            <p>Choose answer models and a separate reviewer below.</p>
          </div>
          <button
            disabled={disabled || busy}
            onClick={async () => {
              setBusy(true);
              setError("");
              try {
                await api("/connection", undefined, "DELETE");
                onDisconnected();
              } catch (e) {
                setError(
                  e instanceof Error ? e.message : "Could not disconnect",
                );
              } finally {
                setBusy(false);
              }
            }}
          >
            Disconnect
          </button>
        </>
      ) : (
        <>
          <div>
            <h2>Connect an AI provider</h2>
            <p>
              Use OpenAI-compatible services such as OpenRouter, OpenAI, Groq,
              Together AI, DeepSeek, or Mistral. Your key stays in the backend
              session and is never saved in your browser or evaluation results.
            </p>
          </div>
          <form onSubmit={(event) => void connect(event)}>
            <label htmlFor="provider">Service</label>
            <select id="provider" value={provider} onChange={(e) => { setProvider(e.target.value); setBaseUrl(""); }} disabled={busy || disabled}>
              <option>OpenRouter</option><option>OpenAI</option><option>Groq</option><option>Together AI</option><option>DeepSeek</option><option>Mistral</option><option>Custom OpenAI-compatible service</option>
            </select>
            {provider === "Custom OpenAI-compatible service" && <><label htmlFor="base-url">API base URL</label><input id="base-url" value={baseUrl} onChange={(e) => setBaseUrl(e.target.value)} placeholder="https://your-service.example/v1" required /></>}
            <p className="provider-note">ai_eval uses the standard <code>/models</code> and <code>/chat/completions</code> endpoints. Keys are validated here and kept only in this backend session.</p>
            <label htmlFor="api-key">{provider} API key</label>
            <div className="key-input">
              <input
                id="api-key"
                type="password"
                autoComplete="off"
                value={key}
                onChange={(e) => setKey(e.target.value)}
                placeholder="Paste your API key"
                maxLength={1024}
                disabled={busy || disabled}
              />
              <button
                className="primary"
                disabled={busy || disabled || !key.trim()}
              >
                {busy ? "Connecting…" : "Connect"}
              </button>
            </div>
          </form>
          <p className="quiet">
            Connecting only validates the key and loads models. Paid calls start
            after you approve an estimate.{" "}
            <a
              href="https://openrouter.ai/keys"
              target="_blank"
              rel="noreferrer"
            >
              Find your provider’s API key
            </a>
          </p>
        </>
      )}
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
    </section>
  );
}
