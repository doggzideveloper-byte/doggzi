import { useEffect, useRef } from "react";
import { useSearchParams } from "react-router-dom";
import { Header, PassportChip, SiteFooter, useReveal } from "@/design-system/components";
import { ChooseSection } from "@/features/choose/ChoosePage";
import { PassportSection } from "@/features/passport/PassportPage";
import { usePetOrDefault } from "@/lib/passport";
import s from "./LandingPage.module.css";

/** "/": Choose cards up top (personalised once a passport exists), Pet Passport creation below. */
export default function LandingPage() {
  const { pet, hasPet, isDemo } = usePetOrDefault();
  const [params] = useSearchParams();
  const slotRef = useRef<HTMLDivElement>(null);
  const passportWrap = useRef<HTMLDivElement>(null);

  useReveal(passportWrap, { threshold: 0.08 });

  // Old "Edit passport" links (/?edit=1) land here and scroll straight to the passport section.
  const editParam = params.get("edit");
  useEffect(() => {
    if (editParam !== "1") return;
    const t = setTimeout(() => document.getElementById("passport")?.scrollIntoView({ behavior: "smooth" }), 50);
    return () => clearTimeout(t);
  }, [editParam]);

  return (
    <div className={s.root}>
      <Header ref={slotRef} right={hasPet && !isDemo ? <PassportChip pet={pet} /> : undefined} />
      <ChooseSection pet={pet} hasPet={hasPet} />
      <div ref={passportWrap}>
        <PassportSection slotRef={slotRef} />
      </div>
      <SiteFooter />
    </div>
  );
}
