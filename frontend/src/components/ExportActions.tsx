import type { AnalysisResult } from "@/lib/types";
import { Copy, Download, RotateCcw } from "lucide-react";
import jsPDF from "jspdf";

export function ExportActions({
  result,
  onReset,
}: {
  result: AnalysisResult;
  onReset: () => void;
}) {
  const copyJSON = async () => {
    await navigator.clipboard.writeText(JSON.stringify(result, null, 2));
  };

  const downloadPDF = () => {
    const doc = new jsPDF({ unit: "pt", format: "a4" });
    const margin = 48;
    let y = margin;
    doc.setFont("helvetica", "bold");
    doc.setFontSize(20);
    doc.text("Fake News Intelligence — Report", margin, y);
    y += 28;
    doc.setFontSize(10);
    doc.setFont("helvetica", "normal");
    doc.text(new Date(result.createdAt).toLocaleString(), margin, y);
    y += 22;

    doc.setFontSize(12);
    doc.setFont("helvetica", "bold");
    doc.text("Claim", margin, y);
    y += 16;
    doc.setFont("helvetica", "normal");
    const claim = doc.splitTextToSize(result.query, 500);
    doc.text(claim, margin, y);
    y += claim.length * 14 + 12;

    const rows: [string, string][] = [
      ["Verdict", result.authenticity],
      ["Confidence", result.confidence],
      ["Reason", result.finalReason],
      ["Truth score", `${Math.round(result.truthScore)} / 100`],
      ["Fake score", `${Math.round(result.fakeScore)} / 100`],
      ["API verdict", result.apiVerdict],
      ["API evidence", `${result.apiEvidenceScore.toFixed(0)}%`],
      ["Language", result.language],
    ];
    rows.forEach(([k, v]) => {
      doc.setFont("helvetica", "bold");
      doc.text(`${k}:`, margin, y);
      doc.setFont("helvetica", "normal");
      doc.text(String(v), margin + 110, y);
      y += 16;
    });

    if (result.reasoning.explanation) {
      y += 8;
      doc.setFont("helvetica", "bold");
      doc.text("Reasoning", margin, y);
      y += 16;
      doc.setFont("helvetica", "normal");
      const ex = doc.splitTextToSize(result.reasoning.explanation, 500);
      doc.text(ex, margin, y);
      y += ex.length * 14 + 12;
    }

    if (result.articles.length) {
      doc.setFont("helvetica", "bold");
      doc.text("Sources", margin, y);
      y += 16;
      doc.setFont("helvetica", "normal");
      result.articles.forEach((a) => {
        const t = doc.splitTextToSize(`• ${a.title} (${a.source ?? ""})`, 500);
        doc.text(t, margin, y);
        y += t.length * 14 + 4;
      });
    }

    doc.save(`fni-report-${result.id.slice(0, 8)}.pdf`);
  };

  const Btn = ({
    onClick,
    icon,
    children,
  }: {
    onClick: () => void;
    icon: React.ReactNode;
    children: React.ReactNode;
  }) => (
    <button
      onClick={onClick}
      className="inline-flex items-center gap-1.5 rounded-full border bg-card px-3 py-1.5 text-xs font-medium transition hover:bg-foreground hover:text-background"
    >
      {icon}
      {children}
    </button>
  );

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Btn onClick={copyJSON} icon={<Copy className="h-3.5 w-3.5" />}>
        Copy JSON
      </Btn>
      <Btn onClick={downloadPDF} icon={<Download className="h-3.5 w-3.5" />}>
        Download PDF
      </Btn>
      <Btn onClick={onReset} icon={<RotateCcw className="h-3.5 w-3.5" />}>
        New analysis
      </Btn>
    </div>
  );
}
