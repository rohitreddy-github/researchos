import { useState } from "react";
import { Link, Navigate } from "react-router-dom";
import { Wordmark } from "@/components/layout/Wordmark";
import { buttonClass } from "@/components/ui/buttonClass";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/cn";
import { DEMO, REPOSITORY } from "@/lib/demo";
import { useTitle } from "@/lib/hooks";

const CAN_DO: [string, string][] = [
  [
    "Search by meaning",
    "Find the paragraph that says what you remember, even when you forgot the words it used.",
  ],
  [
    "Compare papers",
    "Objectives, methods, datasets, results and limitations of up to six papers, side by side.",
  ],
  [
    "Draft a literature review",
    "Eight sections from a topic or a selection of papers. Edit the text, then export it.",
  ],
  [
    "Find research gaps",
    "Limitations that keep coming back, contradicting results and combinations nobody in your library has tried.",
  ],
];

export default function Landing() {
  useTitle(null);
  const signedIn = useAuth((s) => s.accessToken !== null);
  if (signedIn && !DEMO) return <Navigate to="/dashboard" replace />;

  return (
    <div className="mx-auto max-w-6xl px-5 sm:px-8">
      <header className="flex h-16 items-center justify-between">
        <Wordmark />
        {DEMO ? (
          <a href={REPOSITORY} className={buttonClass("ghost")}>
            Code on GitHub
          </a>
        ) : (
          <Link to="/login" className={buttonClass("ghost")}>
            Sign in
          </Link>
        )}
      </header>

      <main>
        <section className="pb-10 pt-14 sm:pt-20">
          <h1 className="max-w-3xl text-[40px] leading-[1.05] tracking-[-0.035em] sm:text-[64px]">
            Ask your papers. Check every answer.
          </h1>
          <p className="mt-5 max-w-xl text-lg text-muted">
            ResearchOS reads the PDFs you upload and answers questions about them. Each
            statement points to the sentence it came from.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            {DEMO ? (
              <Link to="/dashboard" className={buttonClass("primary", "md", "h-11 px-5")}>
                Open the demo
              </Link>
            ) : (
              <>
                <Link to="/register" className={buttonClass("primary", "md", "h-11 px-5")}>
                  Create an account
                </Link>
                <Link to="/login" className={buttonClass("secondary", "md", "h-11 px-5")}>
                  Sign in
                </Link>
              </>
            )}
          </div>
          {DEMO && (
            <p className="mt-4 text-sm text-muted">
              No account needed. The demo has eight sample papers and prepared answers.
            </p>
          )}
        </section>

        <Demo />

        <section className="py-20">
          <h2 className="text-2xl">What else it does with your library</h2>
          <dl className="mt-6 divide-y border-y">
            {CAN_DO.map(([name, text]) => (
              <div key={name} className="grid gap-1 py-5 sm:grid-cols-[16rem_1fr] sm:gap-8">
                <dt className="font-semibold">{name}</dt>
                <dd className="max-w-2xl text-muted">{text}</dd>
              </div>
            ))}
          </dl>
        </section>
      </main>
    </div>
  );
}

// Sentences from page 2 of "Attention Is All You Need" (Vaswani et al., 2017).
const PAGE = [
  "In this work we propose the Transformer, a model architecture eschewing recurrence and instead relying entirely on an attention mechanism to draw global dependencies between input and output.",
  "The Transformer allows for significantly more parallelization and can reach a new state of the art in translation quality after being trained for as little as twelve hours on eight P100 GPUs.",
];

const ANSWER = [
  { text: "It drops recurrence and relies on attention alone", source: 0 },
  { text: "so far more of the work can run in parallel", source: 1 },
];

/** The product's main idea, to try out: choose a source and see it marked on the page. */
function Demo() {
  const [active, setActive] = useState(1);
  return (
    <section
      aria-label="Example answer with its sources"
      className="grid overflow-hidden rounded-2xl border lg:grid-cols-2"
    >
      <div className="p-6 sm:p-9">
        <p className="font-semibold">Why does the Transformer train faster than an RNN?</p>
        <p className="mt-4 text-[17px] leading-8">
          {ANSWER.map(({ text, source }, i) => (
            <span key={source} onMouseEnter={() => setActive(source)}>
              {text}{" "}
              <span className="whitespace-nowrap">
                <button
                  type="button"
                  aria-label={`Source ${source + 1}`}
                  aria-pressed={active === source}
                  onClick={() => setActive(source)}
                  className={cn(
                    "inline-flex size-6 items-center justify-center rounded text-xs font-semibold transition-colors",
                    active === source
                      ? "bg-marker text-ink"
                      : "bg-primary-soft text-primary-text",
                  )}
                >
                  {source + 1}
                </button>
                {i < ANSWER.length - 1 ? "," : "."}
              </span>{" "}
            </span>
          ))}
        </p>
        <p className="mt-6 text-sm text-muted">
          Choose a number to see the sentence behind it.
        </p>
      </div>
      <div className="border-t bg-card p-6 sm:p-9 lg:border-l lg:border-t-0">
        <p className="text-sm text-muted">Attention Is All You Need, page 2</p>
        <p className="mt-4 leading-7">
          {PAGE.map((sentence, i) => (
            <span key={sentence}>
              {i > 0 && " "}
              {active === i ? <mark>{sentence}</mark> : sentence}
            </span>
          ))}
        </p>
      </div>
    </section>
  );
}
