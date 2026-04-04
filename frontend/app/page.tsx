import type { Metadata } from "next";
import WizardStepper from "@/components/OutfitWizard/WizardStepper";

export const metadata: Metadata = {
  title: "Smart Outfit — AI-powered budget stylist",
  description:
    "Get complete outfit recommendations within your budget. AI picks tops, bottoms, shoes, and accessories for every occasion.",
};

export default function Home() {
  return <WizardStepper />;
}
