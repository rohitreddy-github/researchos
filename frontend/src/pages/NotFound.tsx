import { Compass } from "lucide-react";
import { Link } from "react-router-dom";
import { buttonClass } from "@/components/ui/buttonClass";
import { EmptyState } from "@/components/ui/Feedback";
import { useTitle } from "@/lib/hooks";

export default function NotFound() {
  useTitle("Page not found");
  return (
    <EmptyState
      icon={Compass}
      heading="h1"
      title="There is no page at this address"
      action={
        <Link to="/library" className={buttonClass("primary")}>
          Go to your library
        </Link>
      }
    >
      The link may be old, or what it pointed to was deleted.
    </EmptyState>
  );
}
