import { useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowDown, ArrowRight, ArrowUpRight, BriefcaseBusiness, Check, ChevronDown,
  CircleHelp, Compass, FileText, LayoutDashboard, LogOut, MessageCircle,
  Plus, Search, Send, Sparkles, Target, Upload, UserRound, X,
} from "lucide-react";

const api = async (url, options = {}) => {
  const response = await fetch(url, { credentials: "same-origin", ...options });
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Something went wrong.");
  return body;
};

const request = (method, body) => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

const initials = (name = "You") => name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();

function App() {
  const [user, setUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [jobs, setJobs] = useState([]);
  const [companies, setCompanies] = useState([]);
  const [applications, setApplications] = useState([]);
  const [view, setView] = useState("Overview");
  const [loading, setLoading] = useState(true);
  const [authMode, setAuthMode] = useState("login");
  const [authData, setAuthData] = useState({ name: "", email: "", password: "" });
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [chatText, setChatText] = useState("");
  const [messages, setMessages] = useState([]);
  const [chatBusy, setChatBusy] = useState(false);
  const fileRef = useRef(null);
  const chatEndRef = useRef(null);

  const refresh = async () => {
    const data = await api("/api/auth/me");
    if (!data.user) {
      setUser(null);
      setProfile(null);
      return;
    }
    setUser(data.user);
    setProfile(data.profile);
    const [jobData, companyData, applicationData] = await Promise.all([
      api("/api/jobs"), api("/api/companies"), api("/api/applications"),
    ]);
    setJobs(jobData.jobs);
    setCompanies(companyData.companies);
    setApplications(applicationData.applications);
  };

  useEffect(() => {
    refresh().catch((err) => setError(err.message)).finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const filteredJobs = useMemo(() => jobs.filter((job) =>
    `${job.title} ${job.company} ${job.location} ${job.skills.join(" ")}`.toLowerCase().includes(search.toLowerCase()),
  ), [jobs, search]);

  const flash = (message) => {
    setNotice(message);
    setError("");
    window.setTimeout(() => setNotice(""), 3800);
  };

  const fail = (err) => {
    setError(err.message);
    setNotice("");
  };

  const authenticate = async (event) => {
    event.preventDefault();
    try {
      await api(`/api/auth/${authMode}`, request("POST", authData));
      await refresh();
      flash(authMode === "register" ? "Your profile is ready. Add a few skills or upload a resume." : "Welcome back.");
    } catch (err) { fail(err); }
  };

  const logout = async () => {
    try {
      await api("/api/auth/logout", { method: "POST" });
      setUser(null); setProfile(null); setJobs([]); setApplications([]);
      setView("Overview");
    } catch (err) { fail(err); }
  };

  const saveProfile = async (updates) => {
    try {
      const data = await api("/api/profile", request("PUT", { ...profile, ...updates }));
      setProfile(data.profile);
      const jobData = await api("/api/jobs");
      setJobs(jobData.jobs);
      flash("Profile updated. Your matches are refreshed.");
    } catch (err) { fail(err); }
  };

  const uploadResume = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append("resume", file);
    try {
      const data = await api("/api/resume", { method: "POST", body: form });
      setProfile(data.profile);
      await refresh();
      flash(`Resume analyzed. Found ${data.extracted.skills.length} skills.`);
    } catch (err) { fail(err); }
    event.target.value = "";
  };

  const addApplication = async (job) => {
    try {
      await api("/api/applications", request("POST", { job_id: job.id }));
      const data = await api("/api/applications");
      setApplications(data.applications);
      flash(`${job.title} saved to your tracker.`);
    } catch (err) { fail(err); }
  };

  const updateApplication = async (application, status) => {
    try {
      await api(`/api/applications/${application.id}`, request("PATCH", { status }));
      setApplications((items) => items.map((item) => item.id === application.id ? { ...item, status } : item));
      flash("Application status updated.");
    } catch (err) { fail(err); }
  };

  const askAssistant = async (text = chatText) => {
    const question = text.trim();
    if (!question || chatBusy) return;
    setMessages((items) => [...items, { role: "user", text: question }]);
    setChatText("");
    setChatBusy(true);
    try {
      const data = await api("/api/chat", request("POST", { message: question }));
      setMessages((items) => [...items, { role: "assistant", text: data.answer, sources: data.sources }]);
    } catch (err) { fail(err); }
    finally { setChatBusy(false); }
  };

  if (loading) return <div className="loader"><span className="brand-mark">cm</span><span>Finding your next move…</span></div>;
  if (!user) return <AuthPage mode={authMode} setMode={setAuthMode} data={authData} setData={setAuthData} onSubmit={authenticate} error={error} />;

  const nav = [
    { name: "Overview", icon: LayoutDashboard },
    { name: "Explore jobs", icon: Compass },
    { name: "Companies", icon: BriefcaseBusiness },
    { name: "My applications", icon: FileText },
    { name: "Career assistant", icon: MessageCircle },
    { name: "My profile", icon: UserRound },
  ];
  const best = [...jobs].sort((a, b) => b.match_score - a.match_score).slice(0, 3);
  const skillCount = profile?.skills?.length || 0;
  const appliedCount = applications.filter((item) => item.status !== "Saved").length;
  const knownApps = new Set(applications.map((item) => item.job_id));

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <a className="brand" href="#" onClick={(event) => { event.preventDefault(); setView("Overview"); }}>
          <span className="brand-mark">cm</span><span>careermatch<span className="brand-dot">.</span></span>
        </a>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="main-nav">
          {nav.map(({ name, icon: Icon }) => (
            <button key={name} aria-label={name} title={name} className={`nav-item ${view === name ? "active" : ""}`} onClick={() => setView(name)}>
              <Icon size={17} strokeWidth={1.8} /><span>{name}</span>
              {name === "My applications" && applications.length > 0 && <span className="nav-count">{applications.length}</span>}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-tip">
            <div className="tip-icon"><Sparkles size={16} /></div>
            <strong>A little progress goes a long way.</strong>
            <span>Add skills to get more relevant matches.</span>
            <button onClick={() => setView("My profile")}>Improve your profile <ArrowRight size={14} /></button>
          </div>
          <button className="user-card" onClick={logout}>
            <span className="avatar">{initials(user.name)}</span>
            <span className="user-info"><strong>{user.name}</strong><small>Sign out</small></span>
            <LogOut size={15} className="logout-icon" />
          </button>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb"><span>Workspace</span><span className="crumb-slash">/</span><strong>{view}</strong></div>
          <div className="topbar-right">
            <span className="secure-label"><span className="secure-dot" /> Your profile is private</span>
            <button className="top-avatar" title="Sign out" onClick={logout}>{initials(user.name)}</button>
          </div>
        </header>
        {(notice || error) && <div role="status" className={`toast ${error ? "toast-error" : ""}`}>{error || notice}<button onClick={() => { setError(""); setNotice(""); }}><X size={15} /></button></div>}

        {view === "Overview" && <Overview
          user={user} profile={profile} jobs={best} applications={applications} companies={companies}
          totalJobs={jobs.length}
          onNavigate={setView} onSave={addApplication} knownApps={knownApps} onUpload={() => fileRef.current?.click()}
          onEdit={() => setView("My profile")}
        />}
        {view === "Explore jobs" && <JobBoard jobs={filteredJobs} search={search} setSearch={setSearch} knownApps={knownApps} onSave={addApplication} />}
        {view === "Companies" && <CompanyBoard companies={companies} onExplore={() => setView("Explore jobs")} />}
        {view === "My applications" && <Applications items={applications} onStatus={updateApplication} onExplore={() => setView("Explore jobs")} />}
        {view === "Career assistant" && <Assistant messages={messages} text={chatText} setText={setChatText} busy={chatBusy} onSend={askAssistant} endRef={chatEndRef} profile={profile} />}
        {view === "My profile" && <ProfileEditor profile={profile} onSave={saveProfile} onUpload={() => fileRef.current?.click()} />}
        <input ref={fileRef} hidden type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={uploadResume} />
        <footer className="footer"><span>Thoughtful matches. Better next steps.</span><span>CareerMatch <span className="footer-dot">·</span> Your data stays yours.</span></footer>
      </main>
    </div>
  );
}

function AuthPage({ mode, setMode, data, setData, onSubmit, error }) {
  const register = mode === "register";
  return (
    <div className="auth-page">
      <div className="auth-left">
        <a className="brand" href="#"><span className="brand-mark">cm</span><span>careermatch<span className="brand-dot">.</span></span></a>
        <div className="auth-copy">
          <div className="eyebrow"><span className="eyebrow-line" /> A more human way to find work</div>
          <h1>Your next move,<br /><span>made clearer.</span></h1>
          <p>Find roles that fit who you are. See what you already bring, and what to learn next.</p>
          <div className="auth-proof">
            <div className="proof-item"><Target size={17} /><span>Matches you can understand</span></div>
            <div className="proof-item"><Sparkles size={17} /><span>Small, practical next steps</span></div>
            <div className="proof-item"><CircleHelp size={17} /><span>Career guidance, whenever you need it</span></div>
          </div>
        </div>
        <div className="auth-note">A thoughtful start to whatever comes next.</div>
      </div>
      <section className="auth-right">
        <div className="auth-form-wrap">
          <div className="mobile-brand"><span className="brand-mark">cm</span><span>careermatch<span className="brand-dot">.</span></span></div>
          <div className="auth-heading"><span className="form-kicker">{register ? "YOUR NEXT CHAPTER" : "WELCOME BACK"}</span><h2>{register ? "Make room for what's next." : "Good to see you again."}</h2><p>{register ? "Create your free account and make your search feel more like you." : "Sign in and pick up where you left off."}</p></div>
          <form onSubmit={onSubmit} className="auth-form">
            {register && <label>Your name<input required minLength="2" autoComplete="name" placeholder="How should we call you?" value={data.name} onChange={(e) => setData({ ...data, name: e.target.value })} /></label>}
            <label>Email address<input required type="email" autoComplete="email" placeholder="you@example.com" value={data.email} onChange={(e) => setData({ ...data, email: e.target.value })} /></label>
            <label>Password<input required type="password" minLength="8" autoComplete={register ? "new-password" : "current-password"} placeholder={register ? "At least 8 characters" : "Your password"} value={data.password} onChange={(e) => setData({ ...data, password: e.target.value })} /></label>
            {error && <div className="inline-error">{error}</div>}
            <button className="btn-primary auth-submit">{register ? "Create your account" : "Sign in"} <ArrowRight size={16} /></button>
          </form>
          <p className="auth-switch">{register ? "Already have an account?" : "New to CareerMatch?"} <button onClick={() => setMode(register ? "login" : "register")}>{register ? "Sign in" : "Create an account"}</button></p>
          <div className="auth-privacy"><span className="secure-dot" /> Your resume is analyzed privately and is never shared.</div>
        </div>
      </section>
    </div>
  );
}

function Overview({ user, profile, jobs, applications, companies, totalJobs, onNavigate, onSave, knownApps, onUpload, onEdit }) {
  const hasSkills = (profile?.skills || []).length > 0;
  return (
    <div className="page-wrap">
      <div className="welcome-row">
        <div><div className="eyebrow"><span className="eyebrow-line" /> YOUR CAREER, AT YOUR PACE</div><h1>Good morning, {user.name.split(" ")[0]}<span className="period">.</span></h1><p className="welcome-sub">A little clarity can make all the difference. Here's where to begin.</p></div>
        <button className="btn-primary" onClick={onUpload}><Upload size={15} /> Analyze my resume</button>
      </div>
      <div className="stats-grid">
        <Stat icon={Target} label="Profile skills" value={profile?.skills?.length || 0} note={hasSkills ? "Ready for matching" : "Add skills to get started"} />
        <Stat icon={BriefcaseBusiness} label="Roles to explore" value={totalJobs} note="Curated starter catalog" />
        <Stat icon={FileText} label="In your tracker" value={applications.length} note="Saved & active roles" />
        <Stat icon={Compass} label="Companies" value={companies.length} note="Across different industries" />
      </div>
      {!hasSkills && <div className="profile-prompt"><span className="prompt-sparkle"><Sparkles size={18} /></span><div><strong>Start with what you know.</strong><p>Add a few skills or upload your resume so your matches can reflect you.</p></div><button className="text-button" onClick={onEdit}>Add your skills <ArrowRight size={14} /></button></div>}
      <div className="section-heading"><div><div className="eyebrow">A GOOD PLACE TO START</div><h2>Roles that might fit</h2></div><button className="link-button" onClick={() => onNavigate("Explore jobs")}>Explore all roles <ArrowRight size={15} /></button></div>
      <div className="job-grid">{jobs.map((job) => <JobCard key={job.id} job={job} saved={knownApps.has(job.id)} onSave={() => onSave(job)} />)}</div>
      <div className="lower-grid">
        <div className="panel">
          <div className="panel-heading"><div><span className="eyebrow">KEEP THINGS MOVING</span><h3>Your recent activity</h3></div><button className="icon-btn" onClick={() => onNavigate("My applications")}><ArrowUpRight size={17} /></button></div>
          {applications.length ? <div className="activity-list">{applications.slice(0, 3).map((item) => <div className="activity-row" key={item.id}><span className="activity-icon"><BriefcaseBusiness size={15} /></span><span><strong>{item.title}</strong><small>{item.company} · {item.location}</small></span><StatusPill status={item.status} /></div>)}</div> : <EmptyState text="The roles you save will show up here." />}
        </div>
        <div className="assistant-card">
          <div className="assistant-orbit"><MessageCircle size={20} /></div><div className="eyebrow">A HELPFUL SOUNDING BOARD</div><h3>Big question or<br />small next step?</h3><p>Talk through a role, a skill gap, or what's next. Start wherever you are.</p><button className="btn-dark" onClick={() => onNavigate("Career assistant")}>Meet your career assistant <ArrowRight size={15} /></button>
          <div className="assistant-decoration">cm<span>.</span></div>
        </div>
      </div>
    </div>
  );
}

function Stat({ icon: Icon, label, value, note }) {
  return <div className="stat-card"><span className="stat-icon"><Icon size={17} /></span><span className="stat-label">{label}</span><strong>{value}</strong><small>{note}</small></div>;
}

function JobCard({ job, saved, onSave, compact = false }) {
  return (
    <article className={`job-card ${compact ? "job-card-compact" : ""}`}>
      <div className="job-card-top"><div className="company-avatar">{job.company.slice(0, 1)}</div>{job.match_score != null && <span className="match-pill"><span />{job.match_score}% match</span>}</div>
      <span className="company-name">{job.company}</span><h3>{job.title}</h3>
      <div className="job-meta"><span>{job.location}</span><span className="meta-dot">·</span><span>{job.level}</span><span className="meta-dot">·</span><span>{job.salary}</span></div>
      {!compact && job.match_score != null && <div className="match-explain">{job.matched_skills?.length ? <><Check size={13} /><span>Matched: {job.matched_skills.slice(0, 3).join(", ")}</span></> : <><Sparkles size={13} /><span>Add skills to personalize this match</span></>}</div>}
      {!compact && job.missing_skills?.length > 0 && <div className="gap-explain"><span>Next to build</span><strong>{job.missing_skills.slice(0, 3).join(", ")}</strong></div>}
      {!compact && job.experience_gap_years > 0 && <div className="experience-note">{job.experience_gap_years} more year{job.experience_gap_years === 1 ? "" : "s"} of experience requested</div>}
      <div className="skill-tags">{job.skills.slice(0, 4).map((skill) => <span key={skill}>{skill}</span>)}{job.skills.length > 4 && <span>+{job.skills.length - 4}</span>}</div>
      {!compact && <div className="job-card-bottom"><span className="catalog-label"><span /> Sample catalog</span><button className={`save-job ${saved ? "saved" : ""}`} onClick={onSave} disabled={saved}>{saved ? <><Check size={14} /> Saved</> : <><Plus size={14} /> Save role</>}</button></div>}
      {compact && <button className={`save-job compact-save ${saved ? "saved" : ""}`} onClick={onSave} disabled={saved}>{saved ? "Saved to tracker" : "Save to tracker"} <ArrowRight size={14} /></button>}
    </article>
  );
}

function JobBoard({ jobs, search, setSearch, knownApps, onSave }) {
  return <div className="page-wrap"><PageTitle eyebrow="FIND YOUR FIT" title="Explore roles" subtitle="Every match tells you what lines up and what to build next." />
    <div className="catalog-note"><CircleHelp size={16} /><span>This starter catalog is illustrative, not live vacancies. Confirm openings with employers before applying.</span></div>
    <div className="search-bar"><Search size={17} /><input placeholder="Search roles, companies, or skills..." value={search} onChange={(e) => setSearch(e.target.value)} /><span>{jobs.length} roles</span></div>
    {jobs.length ? <div className="job-grid">{jobs.map((job) => <JobCard key={job.id} job={job} saved={knownApps.has(job.id)} onSave={() => onSave(job)} />)}</div> : <div className="empty-panel"><Search size={22} /><h3>No roles match that search</h3><p>Try a different title, company, location, or skill.</p></div>}
  </div>;
}

function CompanyBoard({ companies, onExplore }) {
  return <div className="page-wrap"><PageTitle eyebrow="EXPLORE THE LANDSCAPE" title="Companies to know" subtitle="A starting point for discovering teams and the work they do." />
    <div className="catalog-note"><CircleHelp size={16} /><span>Company and role information is sample data for demonstration, not verified or live employer listings.</span></div>
    <div className="company-grid">{companies.map((company) => <article className="company-card" key={company.name}><div className="company-card-top"><span className="company-avatar company-avatar-lg">{company.name.slice(0, 1)}</span><span className="match-pill"><span />{company.match_score}% fit</span></div><h3>{company.name}</h3><span className="company-industry">{company.industry}</span><div className="company-details"><span><Compass size={14} />{company.location}</span><span><BriefcaseBusiness size={14} />{company.open_roles} open sample roles</span></div><button className="text-button" onClick={onExplore}>Explore matching roles <ArrowRight size={14} /></button></article>)}</div>
  </div>;
}

function Applications({ items, onStatus, onExplore }) {
  const states = ["Saved", "Applied", "Interview", "Offer", "Rejected"];
  return <div className="page-wrap"><PageTitle eyebrow="YOUR NEXT STEPS" title="My applications" subtitle="A calm place to keep track of the roles you're considering." />
    <div className="application-summary"><span><strong>{items.length}</strong> roles tracked</span><span><strong>{items.filter((item) => item.status !== "Saved").length}</strong> applications in progress</span></div>
    {items.length ? <div className="application-list">{items.map((item) => <div className="application-row" key={item.id}><span className="application-icon"><BriefcaseBusiness size={17} /></span><span className="application-role"><strong>{item.title}</strong><small>{item.company} · {item.location}</small></span><label className="status-select"><span className="sr-only">Status</span><select value={item.status} onChange={(e) => onStatus(item, e.target.value)}>{states.map((state) => <option key={state}>{state}</option>)}</select><ChevronDown size={14} /></label></div>)}</div> : <div className="empty-panel"><FileText size={23} /><h3>Your tracker starts with one role</h3><p>Save a role that catches your eye. You can update its status anytime.</p><button className="btn-primary" onClick={onExplore}>Explore roles <ArrowRight size={14} /></button></div>}
  </div>;
}

function ProfileEditor({ profile, onSave, onUpload }) {
  const [skills, setSkills] = useState((profile?.skills || []).join(", "));
  const [years, setYears] = useState(profile?.experience_years || 0);
  const [location, setLocation] = useState(profile?.preferred_location || "");
  const [dirty, setDirty] = useState(false);
  useEffect(() => { setSkills((profile?.skills || []).join(", ")); setYears(profile?.experience_years || 0); setLocation(profile?.preferred_location || ""); }, [profile]);
  return <div className="page-wrap"><PageTitle eyebrow="THE STARTING POINT" title="Your profile" subtitle="Your experience is more than a checklist. Add what feels relevant." />
    <div className="profile-layout"><div className="profile-main panel"><div className="panel-heading"><div><span className="eyebrow">WHAT YOU BRING</span><h3>Skills & experience</h3></div><span className="profile-lock"><span className="secure-dot" /> Private</span></div>
      <label className="editor-label">Skills <span>Separate each skill with a comma</span><textarea rows="4" placeholder="Python, data analysis, communication..." value={skills} onChange={(e) => { setSkills(e.target.value); setDirty(true); }} /></label>
      <label className="editor-label">Years of experience<input type="number" min="0" max="60" step="0.5" value={years} onChange={(e) => { setYears(e.target.value); setDirty(true); }} /></label>
      <label className="editor-label">Preferred location<input placeholder="Remote, New York, or anywhere" value={location} onChange={(e) => { setLocation(e.target.value); setDirty(true); }} /></label>
      <div className="profile-actions"><button className="btn-primary" disabled={!dirty} onClick={() => { onSave({ skills: skills.split(",").map((skill) => skill.trim()).filter(Boolean), experience_years: Number(years), preferred_location: location }); setDirty(false); }}>Save profile <Check size={15} /></button><button className="text-button" onClick={onUpload}><Upload size={14} /> Upload a resume instead</button></div>
    </div><aside className="profile-aside"><div className="upload-card"><span className="upload-icon"><FileText size={19} /></span><h3>Bring your resume</h3><p>We'll look for skills, education, experience, and projects. Nothing is stored outside your private profile.</p><button className="btn-outline" onClick={onUpload}><Upload size={14} /> Choose PDF or DOCX</button><small>Up to 10 MB · Text-based files work best</small></div><div className="gap-card"><Sparkles size={17} /><strong>Make each match useful</strong><p>We show matching skills and gaps for every role, with a practical learning idea for each missing skill.</p></div></aside></div>
  </div>;
}

function Assistant({ messages, text, setText, busy, onSend, endRef, profile }) {
  const prompts = ["Which role fits me best?", "What should I learn next?", "Help me prepare for an interview"];
  return <div className="page-wrap assistant-page"><PageTitle eyebrow="A THOUGHTFUL SOUNDING BOARD" title="Career assistant" subtitle="Ask about roles, skill gaps, or how to make a next step feel manageable." />
    <div className="chat-panel"><div className="chat-top"><div className="assistant-orbit small-orbit"><Sparkles size={16} /></div><span><strong>Your career assistant</strong><small>Grounded in your profile and the sample role catalog</small></span><span className="online-label"><span /> Ready</span></div>
      <div className="chat-messages">{messages.length === 0 && <div className="chat-welcome"><div className="assistant-orbit"><MessageCircle size={20} /></div><h3>Where would you like to begin?</h3><p>{profile?.skills?.length ? "I can use your profile and our role catalog to help you think through what's next." : "Add some skills to your profile for more personal suggestions. You can still ask a general career question."}</p><div className="prompt-chips">{prompts.map((prompt) => <button key={prompt} onClick={() => onSend(prompt)}>{prompt}<ArrowUpRight size={13} /></button>)}</div></div>}
        {messages.map((message, index) => <div className={`message-row ${message.role}`} key={index}><span className="message-avatar">{message.role === "user" ? "you" : "cm"}</span><div className="message-content"><span className="message-by">{message.role === "user" ? "You" : "CareerMatch assistant"}</span><div className="message-bubble">{message.text.split("\n").map((line, i) => <p key={i}>{line}</p>)}</div>{message.sources?.length > 0 && <div className="source-list"><span>ROLE SOURCES</span>{message.sources.map((source) => <div key={source.title}><strong>{source.title}</strong><small>{source.company} · {source.match_score}% profile match</small></div>)}</div>}</div></div>)}
        {busy && <div className="typing-indicator"><span /><span /><span /> Looking at your profile and roles…</div>}<div ref={endRef} />
      </div>
      <form className="chat-input" onSubmit={(event) => { event.preventDefault(); onSend(); }}><input aria-label="Your question" placeholder="Ask a career question..." value={text} onChange={(e) => setText(e.target.value)} maxLength="1000" /><span className="chat-privacy"><span className="secure-dot" /> Private</span><button disabled={!text.trim() || busy} aria-label="Send message"><Send size={16} /></button></form>
      <div className="chat-disclaimer">Guidance is based on your profile and sample data, not a live job feed or professional advice.</div>
    </div>
  </div>;
}

function PageTitle({ eyebrow, title, subtitle }) {
  return <div className="page-title"><div className="eyebrow"><span className="eyebrow-line" />{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div>;
}

function StatusPill({ status }) {
  return <span className={`status-pill status-${status.toLowerCase()}`}>{status}</span>;
}

function EmptyState({ text }) {
  return <div className="empty-state"><span className="empty-state-icon"><ArrowDown size={16} /></span>{text}</div>;
}

export default App;
