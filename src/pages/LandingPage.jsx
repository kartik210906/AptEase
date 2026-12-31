import Navigation from '../components/landing/Navigation.jsx';
import HeroSection from '../components/landing/HeroSection.jsx';
import EcosystemSection from '../components/landing/EcosystemSection.jsx';
import ProductCapabilities from '../components/landing/ProductCapabilities.jsx';
import HowItWorks from '../components/landing/HowItWorks.jsx';
import ResidentExperience from '../components/landing/ResidentExperience.jsx';
import PricingSection from '../components/landing/PricingSection.jsx';
import SocietyCTA from '../components/landing/SocietyCTA.jsx';
import LandingFooter from '../components/landing/LandingFooter.jsx';

export default function LandingPage() {
  return <main className="landing-page"><div className="landing-hero-frame"><Navigation /><HeroSection /></div><EcosystemSection /><ProductCapabilities /><HowItWorks /><ResidentExperience /><PricingSection /><SocietyCTA /><LandingFooter /></main>;
}
