import {
  LayoutDashboard,
  Target,
  Compass,
  GraduationCap,
  FileText,
  Briefcase,
  Bot,
  Github,
  BarChart3,
  Building2,
  Settings,
} from "lucide-react";

export interface NavItem {
  title: string;
  href: string;
  icon: any;
  phase: number;
  isBuilt: boolean;
  description: string;
}

export const NAVIGATION_ITEMS: NavItem[] = [
  {
    title: "Dashboard",
    href: "/dashboard",
    icon: LayoutDashboard,
    phase: 1,
    isBuilt: true,
    description: "Personal career overview and today's next steps.",
  },
  {
    title: "Skills & Gaps",
    href: "/skills",
    icon: Target,
    phase: 2,
    isBuilt: true,
    description: "Evaluated skill matrix, verified levels, and target gap analysis.",
  },
  {
    title: "Career Roadmap",
    href: "/roadmap",
    icon: Compass,
    phase: 3,
    isBuilt: true,
    description: "Deterministic milestone roadmap generated from your gap analysis.",
  },
  {
    title: "Academics",
    href: "/academics",
    icon: GraduationCap,
    phase: 4,
    isBuilt: true,
    description: "Semester units, exams, assignments, and upcoming deadlines.",
  },
  {
    title: "Resume",
    href: "/resume",
    icon: FileText,
    phase: 5,
    isBuilt: true,
    description: "ATS-optimized resume builder and PDF exporter.",
  },
  {
    title: "Verified Jobs",
    href: "/jobs",
    icon: Briefcase,
    phase: 6,
    isBuilt: true,
    description: "Direct job listings from verified companies with match scoring.",
  },
  {
    title: "Interview Prep",
    href: "/interview",
    icon: Bot,
    phase: 7,
    isBuilt: true,
    description: "Deterministic technical interview simulation and rubric reports.",
  },
  {
    title: "GitHub Portfolio",
    href: "/github",
    icon: Github,
    phase: 8,
    isBuilt: true,
    description: "Codebase analysis, repository sync, and project recommendations.",
  },
  {
    title: "Analytics",
    href: "/analytics",
    icon: BarChart3,
    phase: 9,
    isBuilt: true,
    description: "Daily progress rollups, velocity trends, and placement readiness signals.",
  },
  {
    title: "College & TPO",
    href: "/college",
    icon: Building2,
    phase: 10,
    isBuilt: true,
    description: "Institutional cohort readiness, skill gaps, campus drives, and admin metrics.",
  },
  {
    title: "Settings",
    href: "/settings",
    icon: Settings,
    phase: 1,
    isBuilt: true,
    description: "Account settings, preferences, and security management.",
  },
];
