import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Cloud,
  ArrowUpRight,
  ArrowUp,
  MessageSquare,
  FolderOpen,
  ShieldCheck,
  Settings2,
  Plus,
  FileText,
  ChevronDown,
  X,
  LogOut,
  Search,
  UploadCloud,
  Trash2,
  Download,
  BookOpen,
  Layers,
  Network,
  Server,
  Check,
  KeyRound,
  ExternalLink,
  LoaderCircle,
} from "lucide-react";
import { request, download } from "./api";
import { validateUploads } from "./uploads";
import "./styles.css";

const suggestions = [
  {
    icon: Layers,
    tag: "LES FONDAMENTAUX",
    title: "IaaS, PaaS, SaaS : quelles différences ?",
    question: "Quelles sont les différences entre IaaS, PaaS et SaaS ?",
  },
  {
    icon: Network,
    tag: "ARCHITECTURE",
    title: "Comprendre le réseau Kubernetes",
    question:
      "Comment fonctionnent les Services et le réseau dans Kubernetes ?",
  },
  {
    icon: Server,
    tag: "MISE EN PRATIQUE",
    title: "Déployer une application conteneurisée",
    question:
      "Comment déployer une application conteneurisée avec Docker et Kubernetes ?",
  },
];

function App() {
  const [user, setUser] = useState(null),
    [token, setToken] = useState("");
  const [view, setView] = useState("chat"),
    [collection, setCollection] = useState("cloud");
  const [collections, setCollections] = useState([]),
    [docs, setDocs] = useState([]);
  const [messages, setMessages] = useState([]),
    [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false),
    [uploading, setUploading] = useState(false);
  const [error, setError] = useState(""),
    [serviceReady, setServiceReady] = useState(false);
  const [search, setSearch] = useState(""),
    [source, setSource] = useState(null),
    [topK, setTopK] = useState(5);
  const [settings, setSettings] = useState(false),
    [loginBusy, setLoginBusy] = useState(false);
  const [pendingDelete, setPendingDelete] = useState(null);
  const bottom = useRef(null),
    fileInput = useRef(null);
  const sending = useRef(false);
  const uploadingFiles = useRef(false);

  async function loadSession() {
    const me = await request("/me");
    const list = await request("/collections");
    setUser(me);
    setCollections(list);
    setCollection(list[0]?.id || "cloud");
  }
  useEffect(() => {
    if (sessionStorage.getItem("cloudrag_token"))
      loadSession().catch((e) => {
        setError(e.message);
        sessionStorage.removeItem("cloudrag_token");
      });
  }, []);
  useEffect(() => {
    if (!user) return;
    let active = true;
    const refresh = async () => {
      try {
        const data = await request(
          `/documents?collection=${encodeURIComponent(collection)}`,
        );
        if (active) setDocs(data);
      } catch (e) {
        if (active) setError(e.message);
      }
      try {
        const r = await fetch("/api/health/ready");
        if (active) setServiceReady(r.ok);
      } catch {
        if (active) setServiceReady(false);
      }
    };
    refresh();
    const timer = setInterval(refresh, 8000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [user, collection]);
  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  async function login(e) {
    e.preventDefault();
    setError("");
    setLoginBusy(true);
    sessionStorage.setItem("cloudrag_token", token.trim());
    try {
      await loadSession();
      setToken("");
    } catch (e) {
      sessionStorage.removeItem("cloudrag_token");
      setError(e.message);
    } finally {
      setLoginBusy(false);
    }
  }
  async function send(text = question, retryIndex = null, retryContext = null) {
    if (sending.current || text.trim().length < 3) return;
    sending.current = true;
    const q = text.trim();
    const requestContext = retryContext || { collection, top_k: topK };
    setQuestion("");
    setBusy(true);
    setError("");
    setMessages((m) =>
      retryIndex === null
        ? [...m, { role: "user", text: q }]
        : m.filter((_, index) => index !== retryIndex),
    );
    try {
      const result = await request("/ask", {
        method: "POST",
        body: JSON.stringify({ question: q, ...requestContext }),
      });
      setMessages((m) => [...m, { role: "assistant", ...result }]);
    } catch (e) {
      setMessages((m) => [
        ...m,
        { role: "error", text: e.message, question: q, requestContext },
      ]);
    } finally {
      sending.current = false;
      setBusy(false);
    }
  }
  async function upload(files) {
    if (!files.length || uploadingFiles.current) return;
    setError("");
    try {
      validateUploads(files);
    } catch (e) {
      setError(e.message);
      if (fileInput.current) fileInput.current.value = "";
      return;
    }
    uploadingFiles.current = true;
    setUploading(true);
    setError("");
    try {
      for (const file of files) {
        const body = new FormData();
        body.append("file", file);
        await request(
          `/documents?collection=${encodeURIComponent(collection)}`,
          { method: "POST", body },
        );
      }
      setDocs(
        await request(
          `/documents?collection=${encodeURIComponent(collection)}`,
        ),
      );
    } catch (e) {
      setError(e.message);
    } finally {
      uploadingFiles.current = false;
      setUploading(false);
      if (fileInput.current) fileInput.current.value = "";
    }
  }
  async function remove(id) {
    try {
      await request(`/documents?id=${encodeURIComponent(id)}`, {
        method: "DELETE",
      });
      setDocs((d) => d.filter((x) => x.id !== id));
      setPendingDelete(null);
    } catch (e) {
      setError(e.message);
    }
  }
  const indexed = docs.filter((d) => d.status === "indexed").length;
  const visibleDocs = docs.filter((d) =>
    d.name.toLowerCase().includes(search.toLowerCase()),
  );

  if (!user)
    return (
      <div className="login-page">
        <div className="login-art">
          <div className="brand">
            <span className="brand-symbol">
              <Cloud size={25} />
            </span>
            CloudRAG<span className="brand-dot">.</span>
          </div>
          <span className="eyebrow">LE SAVOIR RESTE CHEZ VOUS</span>
          <h1>
            Votre cloud.
            <br />
            Vos documents.
            <br />
            <em>Vos réponses.</em>
          </h1>
          <p>
            Un espace pour comprendre, explorer et apprendre.
            <br />
            Toute l’intelligence de votre documentation, en local.
          </p>
          <div className="login-orbit">
            <Cloud size={85} />
            <span className="orbit-node node-a">
              <FileText />
            </span>
            <span className="orbit-node node-b">
              <ShieldCheck />
            </span>
            <span className="orbit-node node-c">
              <Layers />
            </span>
          </div>
          <div className="local-note">
            <ShieldCheck size={17} /> Corpus et inférence hébergés sur votre
            infrastructure
          </div>
        </div>
        <form className="login-card" onSubmit={login}>
          <span className="small-icon">
            <KeyRound />
          </span>
          <h2>Bienvenue dans votre espace</h2>
          <p>
            Connectez-vous avec le jeton transmis par votre administratrice.
          </p>
          <label htmlFor="token">Jeton d’accès</label>
          <input
            id="token"
            type="password"
            autoComplete="current-password"
            required
            value={token}
            onChange={(e) => setToken(e.target.value)}
            placeholder="Votre jeton personnel"
          />
          {error && (
            <div role="alert" className="error">
              {error}
            </div>
          )}
          <button className="primary" disabled={loginBusy}>
            {loginBusy ? "Connexion…" : "Accéder à CloudRAG"}
            <ArrowUpRight size={18} />
          </button>
          <p className="login-help">
            Projet Cloud & IA · Documentation technique
            <br />
            Accès limité aux collections autorisées
          </p>
        </form>
      </div>
    );

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a
          className="brand"
          href="#"
          onClick={(e) => {
            e.preventDefault();
            setView("chat");
          }}
        >
          <span className="brand-symbol">
            <Cloud size={24} />
          </span>
          CloudRAG<span className="brand-dot">.</span>
        </a>
        <div className="workspace-label">ESPACE DE TRAVAIL</div>
        <button
          className={`nav-item ${view === "chat" ? "active" : ""}`}
          onClick={() => setView("chat")}
        >
          <MessageSquare size={18} />
          Assistant<span className="nav-key">↵</span>
        </button>
        <button
          className={`nav-item ${view === "documents" ? "active" : ""}`}
          onClick={() => setView("documents")}
        >
          <FolderOpen size={18} />
          Bibliothèque<span className="nav-count">{docs.length}</span>
        </button>
        <button
          className="new-chat"
          disabled={busy}
          onClick={() => {
            setMessages([]);
            setView("chat");
            setSource(null);
          }}
        >
          <Plus size={17} />
          Nouvelle conversation
        </button>
        <div className="sidebar-rule" />
        <div className="workspace-label collection-heading">
          VOTRE COLLECTION <BookOpen size={13} />
        </div>
        <div className="collection-card">
          <div className="collection-icon">
            <Cloud size={18} />
          </div>
          <div>
            <strong>
              {collections.find((c) => c.id === collection)?.name}
            </strong>
            <span>
              {indexed} document{indexed > 1 ? "s" : ""} indexé
              {indexed > 1 ? "s" : ""}
            </span>
          </div>
        </div>
        <div className="sidebar-bottom">
          <div className="privacy-card">
            <div>
              <ShieldCheck size={18} />
              <strong>Pensé pour la souveraineté</strong>
            </div>
            <p>
              Vos documents et vos réponses
              <br />
              restent sur votre infrastructure.
            </p>
            <span>
              <i />
              Inférence locale · Ollama
            </span>
          </div>
          <button
            className="profile"
            onClick={() => {
              sessionStorage.removeItem("cloudrag_token");
              setUser(null);
              setDocs([]);
              setMessages([]);
              setError("");
            }}
          >
            <span className="avatar">
              {user.name.slice(0, 2).toUpperCase()}
            </span>
            <span>
              <strong>{user.name}</strong>
              <small>
                {user.role === "admin" ? "Administratrice" : "Étudiante"}
              </small>
            </span>
            <LogOut size={17} />
          </button>
        </div>
      </aside>
      <main>
        <header className="topbar">
          <div className="breadcrumb">
            Mon espace<span>/</span>
            <strong>{view === "chat" ? "Assistant" : "Bibliothèque"}</strong>
          </div>
          <div className="topbar-right">
            <span className={`status-pill ${serviceReady ? "" : "offline"}`}>
              <i />
              {serviceReady ? "Services disponibles" : "Services à vérifier"}
            </span>
            <span className="header-avatar">
              {user.name.slice(0, 1).toUpperCase()}
            </span>
          </div>
        </header>
        <div className="contextbar">
          <span>
            <span className="tiny-cloud">
              <Cloud size={15} />
            </span>
            Documentation technique
          </span>
          <label className="collection-select">
            <select
              aria-label="Collection"
              value={collection}
              disabled={busy || uploading}
              onChange={(e) => {
                setCollection(e.target.value);
                setMessages([]);
                setDocs([]);
                setSource(null);
              }}
            >
              {collections.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            <ChevronDown size={14} />
          </label>
        </div>
        {error && (
          <div className="global-error" role="alert">
            {error}
            <button aria-label="Fermer l’erreur" onClick={() => setError("")}>
              <X size={16} />
            </button>
          </div>
        )}
        {view === "chat" ? (
          <div className={`chat-page ${messages.length ? "has-messages" : ""}`}>
            {!messages.length ? (
              <div className="welcome">
                <div className="welcome-badge">
                  <span /> VOTRE ASSISTANT CLOUD COMPUTING
                </div>
                <div className="hero-icon">
                  <Cloud size={34} />
                  <span>
                    <Check size={12} />
                  </span>
                </div>
                <h1>
                  Le cloud, plus clair.
                  <br />
                  <span>Une question à la fois.</span>
                </h1>
                <p>
                  Explorez votre documentation technique et obtenez des réponses
                  <br className="desktop-break" /> précises, accompagnées de
                  leurs sources.
                </p>
                <div className="suggestions">
                  {suggestions.map((s) => (
                    <button key={s.tag} onClick={() => send(s.question)}>
                      <div>
                        <span className="suggest-icon">
                          <s.icon size={19} />
                        </span>
                        <ArrowUpRight size={16} />
                      </div>
                      <small>{s.tag}</small>
                      <strong>{s.title}</strong>
                    </button>
                  ))}
                </div>
                <div className="corpus-note">
                  <span className="file-stack">
                    <FileText size={15} />
                  </span>
                  <span>
                    {indexed
                      ? `${indexed} documents prêts à être explorés`
                      : "Ajoutez vos premiers documents dans la bibliothèque"}
                  </span>
                  <span className="note-dot">·</span>
                  <button onClick={() => setView("documents")}>
                    Voir la bibliothèque
                    <ArrowUpRight size={13} />
                  </button>
                </div>
              </div>
            ) : (
              <div className="message-list" aria-live="polite">
                {messages.map((m, i) => (
                  <div key={i} className={`message ${m.role}`}>
                    <span className="message-avatar">
                      {m.role === "user" ? (
                        user.name.slice(0, 1).toUpperCase()
                      ) : (
                        <Cloud size={19} />
                      )}
                    </span>
                    <div className="message-body">
                      <strong className="message-author">
                        {m.role === "user" ? "Vous" : "CloudRAG"}
                        {m.role === "assistant" && (
                          <small>
                            {(m.latency_ms / 1000).toFixed(1)} s · {m.model}
                          </small>
                        )}
                      </strong>
                      <p>{m.text || m.answer}</p>
                      {m.role === "error" && m.question && (
                        <button
                          type="button"
                          className="retry-button"
                          disabled={busy}
                          onClick={() => send(m.question, i, m.requestContext)}
                        >
                          Réessayer
                        </button>
                      )}
                      {m.refused && (
                        <span className="refusal">
                          <ShieldCheck size={14} />
                          Information insuffisante dans le corpus
                        </span>
                      )}
                      {m.sources?.length > 0 && (
                        <div className="message-sources">
                          <span>SOURCES CONSULTÉES</span>
                          {m.sources.map((s) => (
                            <button key={s.id} onClick={() => setSource(s)}>
                              <FileText size={14} />
                              <b>[{s.id}]</b>
                              {s.source}
                              {s.page && <small>p. {s.page}</small>}
                              <ExternalLink size={12} />
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                {busy && (
                  <div className="thinking">
                    <LoaderCircle size={17} className="spin" />
                    Recherche dans vos documents et génération locale…
                  </div>
                )}
                <div ref={bottom} />
              </div>
            )}
            <div className="composer-area">
              {settings && (
                <div className="settings-popover">
                  <label>
                    Extraits recherchés <strong>{topK}</strong>
                    <input
                      type="range"
                      min="1"
                      max="8"
                      value={topK}
                      onChange={(e) => setTopK(Number(e.target.value))}
                    />
                  </label>
                  <small>
                    Le seuil de similarité et le découpage se configurent côté
                    serveur.
                  </small>
                </div>
              )}
              <form
                className="composer"
                onSubmit={(e) => {
                  e.preventDefault();
                  send();
                }}
              >
                <textarea
                  aria-label="Votre question"
                  maxLength={2000}
                  rows="2"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      send();
                    }
                  }}
                  placeholder="Que souhaitez-vous comprendre sur le cloud ?"
                  disabled={busy}
                />
                <div className="composer-bottom">
                  <div>
                    <button
                      type="button"
                      className="composer-attach"
                      aria-label="Ajouter des documents"
                      onClick={() => setView("documents")}
                    >
                      <Plus size={19} />
                    </button>
                    <span>
                      <span className="model-dot" />
                      LLM local
                    </span>
                    <span className="composer-divider" />
                    <button
                      type="button"
                      className="settings-button"
                      onClick={() => setSettings(!settings)}
                      aria-expanded={settings}
                    >
                      <Settings2 size={14} />
                      Paramètres
                    </button>
                  </div>
                  <button
                    className="send-button"
                    aria-label="Envoyer la question"
                    disabled={busy || question.trim().length < 3}
                  >
                    <ArrowUp size={20} />
                  </button>
                </div>
              </form>
              <div className="composer-hint">
                <span>
                  <ShieldCheck size={12} />
                  Réponses fondées sur vos documents. Vérifiez toujours les
                  sources.
                </span>
                <span>Entrée pour envoyer</span>
              </div>
            </div>
          </div>
        ) : (
          <div className="library-page">
            <div className="page-heading">
              <div>
                <span className="eyebrow">VOTRE BASE DE CONNAISSANCES</span>
                <h1>
                  La bibliothèque<span>.</span>
                </h1>
                <p>Les ressources qui donnent du contexte à vos réponses.</p>
              </div>
              {user.role === "admin" && (
                <button
                  className="primary"
                  disabled={uploading}
                  onClick={() => fileInput.current.click()}
                >
                  <Plus size={17} />
                  Ajouter des documents
                </button>
              )}
            </div>
            <div className="library-stats">
              <div>
                <span>Documents</span>
                <strong>
                  {docs.length}
                  <FileText size={23} />
                </strong>
              </div>
              <div>
                <span>Prêts à être consultés</span>
                <strong>
                  {indexed}
                  <Check size={23} />
                </strong>
              </div>
              <div>
                <span>Segments indexés</span>
                <strong>
                  {docs.reduce((n, d) => n + (d.chunks || 0), 0)}
                  <Layers size={23} />
                </strong>
              </div>
            </div>
            {user.role === "admin" && (
              <div
                className="dropzone"
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => {
                  e.preventDefault();
                  if (!uploading) upload([...e.dataTransfer.files]);
                }}
              >
                <UploadCloud size={28} />
                <strong>
                  {uploading
                    ? "Dépôt en cours…"
                    : "Un document, de nouvelles réponses."}
                </strong>
                <p>
                  Glissez vos fichiers ici ou{" "}
                  <button
                    disabled={uploading}
                    onClick={() => fileInput.current.click()}
                  >
                    parcourez votre ordinateur
                  </button>
                </p>
                <span>
                  PDF, DOCX, TXT · 20 Mio maximum par fichier · Indexation
                  automatique
                </span>
                <input
                  ref={fileInput}
                  type="file"
                  accept=".pdf,.docx,.txt"
                  multiple
                  hidden
                  onChange={(e) => upload([...e.target.files])}
                />
              </div>
            )}
            <div className="documents-heading">
              <h2>
                Tous les documents <span>{docs.length}</span>
              </h2>
              <div className="search">
                <Search size={16} />
                <input
                  aria-label="Rechercher un document"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Rechercher un document…"
                />
              </div>
            </div>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>NOM DU DOCUMENT</th>
                    <th>AJOUTÉ LE</th>
                    <th>TAILLE</th>
                    <th>STATUT</th>
                    <th>
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {visibleDocs.map((d) => (
                    <tr key={d.id}>
                      <td>
                        <span className="document-name">
                          <span className="document-icon">
                            <FileText size={20} />
                          </span>
                          <span>
                            <strong>{d.name}</strong>
                            <small>
                              {d.chunks || 0} segments
                              {d.error ? ` · ${d.error}` : ""}
                            </small>
                          </span>
                        </span>
                      </td>
                      <td>{new Date(d.date).toLocaleDateString("fr-FR")}</td>
                      <td>{(d.size / 1024).toFixed(1)} Ko</td>
                      <td>
                        <span className={`doc-status ${d.status}`}>
                          <i />
                          {{
                            indexed: "Indexé",
                            pending: "En attente",
                            processing: "Traitement",
                            error: "Erreur",
                          }[d.status] || d.status}
                        </span>
                      </td>
                      <td>
                        <div className="row-actions">
                          <button
                            aria-label={`Télécharger ${d.name}`}
                            onClick={() =>
                              download(d.id, d.name).catch((e) =>
                                setError(e.message),
                              )
                            }
                          >
                            <Download size={16} />
                          </button>
                          {user.role === "admin" && (
                            <button
                              aria-label={`Supprimer ${d.name}`}
                              onClick={() => setPendingDelete(d)}
                            >
                              <Trash2 size={16} />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {!visibleDocs.length && (
                <div className="empty-docs">
                  <BookOpen size={30} />
                  <strong>
                    {search
                      ? "Aucun document ne correspond"
                      : "Votre bibliothèque attend ses premiers documents"}
                  </strong>
                  <p>
                    {search
                      ? "Essayez un autre terme de recherche."
                      : "Commencez avec le corpus cloud computing fourni dans le projet."}
                  </p>
                </div>
              )}
            </div>
            <div className="library-footer">
              <ShieldCheck size={14} />
              Stockage MinIO local · L’indexation est effectuée par un worker
              séparé.
            </div>
          </div>
        )}
        <footer className="app-footer">
          <span>
            CLOUD & IA <span> / </span> PROJET RAG SOUVERAIN
          </span>
          <span>Conçu pour apprendre. Hébergé chez vous.</span>
        </footer>
      </main>
      {source && (
        <div className="modal-backdrop" onClick={() => setSource(null)}>
          <section
            className="source-modal"
            role="dialog"
            aria-modal="true"
            aria-label="Extrait source"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              className="modal-close"
              aria-label="Fermer la source"
              onClick={() => setSource(null)}
            >
              <X />
            </button>
            <span className="eyebrow">SOURCE [{source.id}]</span>
            <h2>{source.source}</h2>
            <p className="source-meta">
              {source.page
                ? `Page ${source.page}`
                : "Document sans pagination fiable"}{" "}
              · Similarité : {source.score}
              <br />
              Document daté du{" "}
              {new Date(source.date).toLocaleDateString("fr-FR")}
            </p>
            <blockquote>{source.excerpt}</blockquote>
            <button
              className="primary"
              onClick={() =>
                download(source.document_id, source.source).catch((e) =>
                  setError(e.message),
                )
              }
            >
              <Download size={16} />
              Télécharger l’original
            </button>
          </section>
        </div>
      )}
      {pendingDelete && (
        <div className="modal-backdrop">
          <section
            className="source-modal"
            role="dialog"
            aria-modal="true"
            aria-label="Confirmer la suppression"
          >
            <h2>Supprimer ce document ?</h2>
            <p>{pendingDelete.name}</p>
            <p>
              Le fichier et ses segments seront retirés de cette collection.
            </p>
            <div className="confirm-actions">
              <button
                className="secondary"
                onClick={() => setPendingDelete(null)}
              >
                Annuler
              </button>
              <button
                className="danger"
                onClick={() => remove(pendingDelete.id)}
              >
                Supprimer
              </button>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
