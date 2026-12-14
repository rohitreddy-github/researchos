import { cn } from "@/lib/cn";

/** A highlighted line in a page: the product in one picture. */
export function Wordmark({ textClassName }: { textClassName?: string }) {
  return (
    <span className="flex items-center gap-2.5">
      <svg aria-hidden viewBox="0 0 32 32" className="size-7 shrink-0">
        <rect width="32" height="32" rx="7" fill="#2563eb" />
        <path
          d="M8 9.5h16M8 22.5h9"
          stroke="#fff"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        <rect x="6" y="13" width="20" height="6" rx="1.5" fill="#fde047" />
      </svg>
      <span className={cn("text-[17px] font-bold tracking-tight", textClassName)}>
        ResearchOS
      </span>
    </span>
  );
}
