"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  api,
  ApiError,
  type Analysis,
  type Education,
  type Experience,
  type Project,
  type Resume,
  type Skill,
} from "@/lib/api";
import FieldList from "@/components/FieldList";
import PageHeader from "@/components/PageHeader";
import StatusBadge from "@/components/StatusBadge";
import { ErrorBox, Loading, Notice, Warning } from "@/components/States";
import { card, chip, dangerButton, primaryButton, secondaryButton, sectionTitle, wrap } from "@/components/ui";

const WARNINGS: Record<string, string> = {
  little_text_found:
    "Very little text was found. The file may be a scan or an image. Add your details manually below.",
};

// The resume reader uses the same names (SKILL_CATALOG in backend/app/ai/heuristic.py).
const SKILL_CATEGORIES = [
  "Programming languages",
  "Web and frameworks",
  "Databases",
  "Tools and platforms",
  "Data and AI",
  "Core concepts",
  "Soft skills",
];

const SECTIONS: { key: keyof Analysis; label: string }[] = [
  { key: "skills", label: "Skills" },
  { key: "projects", label: "Projects" },
  { key: "experiences", label: "Experience" },
  { key: "education", label: "Education" },
];

function messageOf(e: unknown, fallback: string): string {
  return e instanceof ApiError ? e.message : fallback;
}

function ResumeDetailContent() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();

  const [resume, setResume] = useState<Resume | null>(null);
  const [draft, setDraft] = useState<Analysis | null>(null);
  const [dirty, setDirty] = useState(false);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [section, setSection] = useState<keyof Analysis>("skills");

  const loadResume = useCallback(async () => {
    try {
      setResume(await api.getResume(id));
      setError(null);
    } catch (e) {
      setError(messageOf(e, "Could not load this resume."));
    }
  }, [id]);

  // Load resume when the page opens or the ID changes.
  useEffect(() => {
    let cancelled = false;

    async function fetchResume() {
      try {
        const data = await api.getResume(id);

        if (!cancelled) {
          setResume(data);
          setError(null);
        }
      } catch (e) {
        if (!cancelled) {
          setError(messageOf(e, "Could not load this resume."));
        }
      }
    }

    fetchResume();

    return () => {
      cancelled = true;
    };
  }, [id]);

  // Poll while the worker is busy.
  const status = resume?.status;

  useEffect(() => {
    if (status !== "uploaded" && status !== "processing") return;

    const timer = setInterval(loadResume, 2000);

    return () => clearInterval(timer);
  }, [status, loadResume]);

  // Load the extracted details once they are ready.
  const ready = status === "needs_review" || status === "completed";

  useEffect(() => {
    if (!ready || draft !== null) return;

    let cancelled = false;

    async function fetchAnalysis() {
      try {
        const a = await api.getAnalysis(id);

        if (!cancelled) {
          setDraft({
            skills: a.skills,
            projects: a.projects,
            experiences: a.experiences,
            education: a.education,
          });
        }
      } catch (e) {
        if (!cancelled) {
          setError(
            messageOf(e, "Could not load the extracted details.")
          );
        }
      }
    }

    fetchAnalysis();

    return () => {
      cancelled = true;
    };
  }, [ready, draft, id]);

  function update<K extends keyof Analysis>(
    key: K,
    value: Analysis[K]
  ) {
    setDraft((d) => (d ? { ...d, [key]: value } : d));
    setDirty(true);
    setNotice(null);
  }

  async function save(): Promise<boolean> {
    if (!draft) return false;

    setWorking(true);
    setError(null);

    try {
      await api.saveAnalysis(id, draft);
      setDirty(false);
      await loadResume();
      return true;
    } catch (e) {
      setError(messageOf(e, "Could not save your changes."));
      return false;
    } finally {
      setWorking(false);
    }
  }

  async function onSave() {
    if (await save()) {
      setNotice("Changes saved. Confirm when everything looks right.");
    }
  }

  async function onConfirm() {
    if (dirty && !(await save())) return;

    setWorking(true);
    setError(null);

    try {
      setResume(await api.confirmResume(id));
      setNotice("Resume confirmed. It can now be used for practice.");
    } catch (e) {
      setError(messageOf(e, "Could not confirm the resume."));
    } finally {
      setWorking(false);
    }
  }

  async function onReprocess() {
    if (!window.confirm("Read the file again? Your edits will be replaced.")) {
      return;
    }

    setWorking(true);
    setError(null);

    try {
      setResume(await api.reprocessResume(id));
      setDraft(null);
      setDirty(false);
      setNotice(null);
    } catch (e) {
      setError(messageOf(e, "Could not restart processing."));
    } finally {
      setWorking(false);
    }
  }

  async function onDelete() {
    if (
      !window.confirm(
        "Delete this resume and all details extracted from it?"
      )
    ) {
      return;
    }

    setWorking(true);

    try {
      await api.deleteResume(id);
      router.push("/resume");
    } catch (e) {
      setError(messageOf(e, "Could not delete the resume."));
      setWorking(false);
    }
  }

  if (!resume && !error) return <PageLoading />;

  const confirmed = status === "completed" && !dirty;

  return (
    <>
      <PageHeader
        title={resume?.original_filename ?? "Resume"}
        description={
          ready ? "Check what we found. Correct anything that is wrong, add what is missing, then confirm." : undefined
        }
        before={
          <Link
            href="/resume"
            className="mb-2 inline-flex min-h-11 items-center font-semibold text-[#9fb0ff] underline underline-offset-4 hover:text-white"
          >
            Back to resumes
          </Link>
        }
      >
        {resume && <StatusBadge status={resume.status} />}
      </PageHeader>

      <div className={`${wrap} py-10`}>
        <div className="space-y-4 not-empty:mb-8">
          {error && <ErrorBox message={error} />}
          {notice && <Notice>{notice}</Notice>}
          {resume?.status === "failed" && <ErrorBox message={resume.status_message ?? "Processing failed."} />}
          {resume?.status_message && resume.status === "needs_review" && <Warning>{resume.status_message}</Warning>}
          {resume?.extraction_warnings.map((w) => (
            <Warning key={w}>{WARNINGS[w] ?? w}</Warning>
          ))}
        </div>

        {(status === "uploaded" || status === "processing") && (
          <Loading label="Reading your resume. This usually takes a few seconds..." />
        )}

        {ready && draft && (
          <div role="group" aria-label="Resume sections" className="mb-7 flex flex-wrap gap-2.5">
            {SECTIONS.map((s) => (
              <button
                key={s.key}
                type="button"
                aria-pressed={section === s.key}
                onClick={() => setSection(s.key)}
                className={chip(section === s.key)}
              >
                {s.label} {draft[s.key].length}
              </button>
            ))}
          </div>
        )}

        {resume && (
          <div className="flex flex-wrap items-start gap-x-9 gap-y-8">
            {ready && draft && (
              <div className="min-w-0 flex-[999_1_560px]">
                {section === "skills" && (
                  <FieldList
                    title="Skills"
                    items={draft.skills}
                    fields={[
                      { key: "name", label: "Skill" },
                      { key: "category", label: "Category", options: SKILL_CATEGORIES },
                    ]}
                    onChange={(items) => update("skills", items as Skill[])}
                    addLabel="Add skill"
                    max={60}
                  />
                )}
                {section === "projects" && (
                  <FieldList
                    title="Projects"
                    items={draft.projects}
                    fields={[
                      { key: "name", label: "Project name" },
                      { key: "technologies", label: "Technologies" },
                      { key: "description", label: "Description", multiline: true },
                    ]}
                    onChange={(items) => update("projects", items as Project[])}
                    addLabel="Add project"
                    max={15}
                  />
                )}
                {section === "experiences" && (
                  <FieldList
                    title="Experience"
                    items={draft.experiences}
                    fields={[
                      { key: "company", label: "Company or organisation" },
                      { key: "role", label: "Role" },
                      { key: "dates", label: "Date" },
                      { key: "description", label: "Description", multiline: true },
                    ]}
                    onChange={(items) => update("experiences", items as Experience[])}
                    addLabel="Add experience"
                    max={15}
                  />
                )}
                {section === "education" && (
                  <FieldList
                    title="Education"
                    items={draft.education}
                    fields={[
                      { key: "institution", label: "Institution" },
                      { key: "degree", label: "Degree" },
                      { key: "field", label: "Field of study" },
                      { key: "grade", label: "Grade or marks" },
                      { key: "dates", label: "Date" },
                    ]}
                    onChange={(items) => update("education", items as Education[])}
                    addLabel="Add education"
                    max={10}
                  />
                )}
              </div>
            )}

            <aside className={`${card} flex min-w-0 flex-[1_1_280px] flex-col gap-3 p-6 sm:max-w-md`}>
              {ready ? (
                <>
                  <h2 className={sectionTitle}>
                    {dirty ? "Unsaved changes" : confirmed ? "Resume confirmed" : "Ready to confirm?"}
                  </h2>
                  <p className="mb-2 text-muted">
                    {dirty
                      ? "Confirming also saves your edits."
                      : confirmed
                        ? "It can be used for practice."
                        : "Look through all four sections first. You can still edit after confirming."}
                  </p>
                  <button onClick={onConfirm} disabled={working || confirmed} className={primaryButton}>
                    {confirmed ? "Confirmed" : "Confirm details"}
                  </button>
                  <button onClick={onSave} disabled={working || !dirty} className={secondaryButton}>
                    Save changes
                  </button>
                </>
              ) : (
                <h2 className={sectionTitle}>This file</h2>
              )}
              {(ready || status === "failed") && (
                <button onClick={onReprocess} disabled={working} className={secondaryButton}>
                  Read file again
                </button>
              )}
              <button onClick={onDelete} disabled={working} className={dangerButton}>
                Delete resume
              </button>
            </aside>
          </div>
        )}
      </div>
    </>
  );
}

function PageLoading() {
  return (
    <>
      <PageHeader title="Resume" />
      <div className={`${wrap} py-10`}>
        <Loading />
      </div>
    </>
  );
}

export default function ResumeDetailPage() {
  return (
    <Suspense fallback={<PageLoading />}>
      <ResumeDetailContent />
    </Suspense>
  );
}