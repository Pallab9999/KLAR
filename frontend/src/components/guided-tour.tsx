"use client"

import { useEffect, useState } from "react"
import dynamic from "next/dynamic"
import { usePathname } from "next/navigation"

// React Joyride must be loaded dynamically without SSR
const Joyride = dynamic(() => import("react-joyride"), { ssr: false })

export function GuidedTour() {
  const [run, setRun] = useState(false)
  const pathname = usePathname()

  // Only run the tour on the dashboard initially
  useEffect(() => {
    if (pathname === "/dashboard" && !localStorage.getItem("klar_tour_completed")) {
      // Delay slightly to ensure UI is rendered
      const timer = setTimeout(() => setRun(true), 1000)
      return () => clearTimeout(timer)
    }
  }, [pathname])

  const handleJoyrideCallback = (data: any) => {
    const { status } = data
    const finishedStatuses = ["finished", "skipped"]

    if (finishedStatuses.includes(status)) {
      setRun(false)
      localStorage.setItem("klar_tour_completed", "true")
    }
  }

  const steps = [
    {
      target: ".tour-kpi-cards",
      content: "Welcome to KLAR! Here you can see your organization's health score and the total estimated cost of friction.",
      disableBeacon: true,
    },
    {
      target: ".tour-bottleneck-list",
      content: "This is where AI-detected bottlenecks are prioritized by severity and cost.",
    },
    {
      target: ".tour-live-signals",
      content: "Real-time signals from Slack, Jira, and Gmail appear here as they are ingested.",
    },
    {
      target: ".tour-nav-mirror-map",
      content: "Click here to view your organization's workflows visualized as an interactive graph.",
    },
  ]

  return (
    <Joyride
      steps={steps}
      run={run}
      continuous={true}
      scrollToFirstStep={true}
      showProgress={true}
      showSkipButton={true}
      callback={handleJoyrideCallback}
      styles={{
        options: {
          primaryColor: "#6366f1",
          textColor: "#1f2937",
          backgroundColor: "#ffffff",
          zIndex: 1000,
        },
      }}
    />
  )
}
