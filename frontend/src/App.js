import { useEffect, useRef, useState } from 'react';
import './App.css';
import RavanLinkLogo from './RavanLinkLogo';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const initialMessages = [
  {
    role: 'assistant',
    content:
      'Hello, I am your healthcare support assistant. Tell me what symptoms, feelings, or concerns you are having today.',
    meta: {
      risk: 'low',
      tags: ['welcome', 'support'],
    },
  },
];

const providerPresets = {
  openai: {
    label: 'OpenAI',
    baseUrl: 'https://api.openai.com/v1',
  },
  openaiCompatible: {
    label: 'OpenAI Compatible',
    baseUrl: 'http://localhost:1234/v1',
  },
};

function getSavedProviderSettings() {
  const defaults = {
    provider: 'openaiCompatible',
    baseUrl: providerPresets.openaiCompatible.baseUrl,
    apiKey: '',
    selectedModel: '',
  };

  try {
    const saved = JSON.parse(localStorage.getItem('healthcare-provider-settings'));
    return { ...defaults, ...saved, apiKey: saved?.apiKey || '' };
  } catch (error) {
    return defaults;
  }
}

function normalizeBaseUrl(rawBaseUrl) {
  const trimmedBaseUrl = rawBaseUrl.trim().replace(/\/$/, '');

  if (!trimmedBaseUrl) {
    return '';
  }

  return trimmedBaseUrl.endsWith('/v1') ? trimmedBaseUrl : `${trimmedBaseUrl}/v1`;
}

function getInitialTheme() {
  const savedTheme = localStorage.getItem('healthcare-theme');

  if (savedTheme === 'dark' || savedTheme === 'light') {
    return savedTheme;
  }

  if (typeof window.matchMedia !== 'function') {
    return 'light';
  }

  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

function getRiskClass(risk) {
  if (risk === 'high') {
    return 'riskHigh';
  }

  if (risk === 'medium') {
    return 'riskMedium';
  }

  return 'riskLow';
}

function getFriendlyErrorMessage(message) {
  const lowerMessage = message.toLowerCase();

  if (lowerMessage.includes('base_url is required')) {
    return 'Base URL is required. Add the provider Base URL before fetching models or chatting.';
  }

  if (lowerMessage.includes('api_key is required')) {
    return 'API key is required. Add a valid provider API key.';
  }

  return message;
}

async function readApiError(response, fallbackMessage) {
  try {
    const data = await response.json();
    const detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail || data);
    return getFriendlyErrorMessage(detail || fallbackMessage);
  } catch (error) {
    const text = await response.text();
    return getFriendlyErrorMessage(text || fallbackMessage);
  }
}

function App() {
  const [theme, setTheme] = useState(getInitialTheme);
  const [providerSettings, setProviderSettings] = useState(getSavedProviderSettings);
  const [availableModels, setAvailableModels] = useState([]);
  const [modelStatus, setModelStatus] = useState('');
  const [isFetchingModels, setIsFetchingModels] = useState(false);
  const [messages, setMessages] = useState(initialMessages);
  const [input, setInput] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState('');
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    localStorage.setItem('healthcare-theme', theme);
  }, [theme]);

  useEffect(() => {
    localStorage.setItem('healthcare-provider-settings', JSON.stringify(providerSettings));
  }, [providerSettings]);

  function toggleTheme() {
    setTheme((currentTheme) => (currentTheme === 'dark' ? 'light' : 'dark'));
  }

  function updateProviderSetting(field, value) {
    setProviderSettings((currentSettings) => ({
      ...currentSettings,
      [field]: value,
    }));
    
    // Hide model list after selecting a model
    if (field === 'selectedModel' && value) {
      setAvailableModels([]);
      setModelStatus(`Model selected: ${value}`);
    }
  }

  function handleProviderChange(provider) {
    setAvailableModels([]);
    setModelStatus('');
    setProviderSettings((currentSettings) => ({
      ...currentSettings,
      provider,
      baseUrl: providerPresets[provider]?.baseUrl || currentSettings.baseUrl,
      selectedModel: '',
    }));
  }

  async function fetchModels() {
    const baseUrl = normalizeBaseUrl(providerSettings.baseUrl);

    if (!baseUrl) {
      setModelStatus('Base URL is required before fetching models.');
      return;
    }

    setIsFetchingModels(true);
    setModelStatus('Fetching models...');

    try {
      const response = await fetch(`${API_URL}/models/fetch`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          base_url: baseUrl,
          api_key: providerSettings.apiKey,
        }),
      });

      if (!response.ok) {
        throw new Error(
          await readApiError(response, `Model fetch failed with status ${response.status}`)
        );
      }

      const data = await response.json();
      const modelIds = (Array.isArray(data) ? data : data.data || [])
        .map((model) => (typeof model === 'string' ? model : model.id))
        .filter(Boolean)
        .sort();

      setAvailableModels(modelIds);
      setModelStatus(modelIds.length ? `${modelIds.length} models loaded.` : 'No models found.');

      if (modelIds.length && !providerSettings.selectedModel) {
        updateProviderSetting('selectedModel', modelIds[0]);
      }
    } catch (fetchError) {
      setModelStatus(fetchError.message || 'Could not fetch models. Check Base URL, API key, and provider availability.');
    } finally {
      setIsFetchingModels(false);
    }
  }

  async function sendMessage(messageText) {
    const trimmedMessage = messageText.trim();

    if (!trimmedMessage || isSending) {
      return;
    }

    const userMessage = { role: 'user', content: trimmedMessage };
    const nextMessages = [...messages, userMessage];

    setMessages(nextMessages);
    setInput('');
    setError('');
    setIsSending(true);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          messages: nextMessages.map(({ role, content }) => ({ role, content })),
          model: providerSettings.selectedModel || null,
          base_url: normalizeBaseUrl(providerSettings.baseUrl) || null,
          api_key: providerSettings.apiKey || null,
          temperature: 0.3,
        }),
      });

      if (!response.ok) {
        throw new Error(
          await readApiError(response, 'The healthcare service did not respond successfully.')
        );
      }

      const data = await response.json();

      setMessages((currentMessages) => [
        ...currentMessages,
        {
          role: 'assistant',
          content: data.assistant_message,
          meta: {
            risk: data.risk,
            tags: data.triage_tags || [],
            model: data.used_model,
            traceId: data.trace_id,
          },
        },
      ]);
    } catch (sendError) {
      setError(
        sendError.message || 'Unable to reach the backend. Start the FastAPI server on port 8000 and try again.'
      );
    } finally {
      setIsSending(false);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    sendMessage(input);
  }

  function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      sendMessage(input);
    }
  }

  return (
    <main className="dashboard" data-theme={theme}>
      <aside className="sidebar" aria-label="Healthcare dashboard summary">
        <div className="brandBlock">
          <RavanLinkLogo />
          <div>
            <p className="eyebrow">RavanLink</p>
            <h1>Healthcare Dashboard</h1>
          </div>
        </div>

        <button
          className="themeToggle"
          type="button"
          onClick={toggleTheme}
          aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
        >
          <span>{theme === 'dark' ? '☀' : '☾'}</span>
          {theme === 'dark' ? 'Light Mode' : 'Dark Mode'}
        </button>

        <section className="providerCard" aria-label="AI provider settings">
          <div className="sectionHeading">
            <p className="cardLabel">AI Provider</p>
            <h2>Model Setup</h2>
          </div>

          <label>
            Provider
            <select
              value={providerSettings.provider}
              onChange={(event) => handleProviderChange(event.target.value)}
            >
              {Object.entries(providerPresets).map(([value, preset]) => (
                <option key={value} value={value}>
                  {preset.label}
                </option>
              ))}
            </select>
          </label>

          <label>
            Base URL
            <input
              type="url"
              value={providerSettings.baseUrl}
              onChange={(event) => updateProviderSetting('baseUrl', event.target.value)}
              placeholder="https://api.example.com/v1"
            />
          </label>

          <label>
            API Key
            <input
              type="password"
              value={providerSettings.apiKey}
              onChange={(event) => updateProviderSetting('apiKey', event.target.value)}
              placeholder="sk-..."
              autoComplete="off"
            />
          </label>

          <button className="fetchModelsButton" type="button" onClick={fetchModels} disabled={isFetchingModels}>
            {isFetchingModels ? 'Fetching...' : 'Fetch Models'}
          </button>

          <label>
            Active Model
            <input
              value={providerSettings.selectedModel}
              onChange={(event) => updateProviderSetting('selectedModel', event.target.value)}
              placeholder="gpt-4o-mini or provider model id"
            />
          </label>

          {availableModels.length > 0 && (
            <div className="modelList" aria-label="Fetched model list">
              <p>Fetched Models</p>
              <div>
                {availableModels.map((model) => (
                  <button
                    key={model}
                    className={providerSettings.selectedModel === model ? 'selectedModel' : ''}
                    type="button"
                    onClick={() => updateProviderSetting('selectedModel', model)}
                  >
                    {model}
                  </button>
                ))}
              </div>
            </div>
          )}

          {modelStatus && <p className="modelStatus">{modelStatus}</p>}
        </section>

      </aside>

      <section className="chatPanel" aria-label="Healthcare chat assistant">
        <header className="chatHeader">
          <div>
            <p className="eyebrow">Patient Conversation</p>
            <h2>Care Assistant Chat</h2>
          </div>
          <div className="liveBadge">
            <span></span>
            Backend: {API_URL}
          </div>
        </header>

        <div className="messages" aria-live="polite">
          {messages.map((message, index) => (
            <article key={`${message.role}-${index}`} className={`message ${message.role}`}>
              <div className="messageAvatar">{message.role === 'user' ? 'You' : 'AI'}</div>
              <div className="messageBubble">
                <p>{message.content}</p>
                {message.meta && (
                  <div className="messageMeta">
                    <span className={getRiskClass(message.meta.risk)}>Risk: {message.meta.risk}</span>
                    {message.meta.tags?.map((tag) => (
                      <span key={tag}>{tag}</span>
                    ))}
                    {message.meta.traceId && <span>Trace: {message.meta.traceId}</span>}
                  </div>
                )}
              </div>
            </article>
          ))}
          {isSending && (
            <article className="message assistant">
              <div className="messageAvatar">AI</div>
              <div className="messageBubble typing">Analyzing symptoms and preparing a safe response...</div>
            </article>
          )}
          <div ref={messagesEndRef} />
        </div>

        {error && <div className="errorBanner">{error}</div>}

        <form className="composer" onSubmit={handleSubmit}>
          <textarea
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Describe your symptoms, mood, duration, severity, and any urgent warning signs..."
            rows="3"
          />
          <button type="submit" disabled={isSending || !input.trim()}>
            {isSending ? 'Sending...' : 'Send'}
          </button>
        </form>
      </section>
    </main>
  );
}

export default App;
