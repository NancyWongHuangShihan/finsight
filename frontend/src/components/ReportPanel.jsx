import CompanyCard from './CompanyCard'

export default function ReportPanel({ companies }) {
  if (!companies.length) {
    return (
      <div className="report-empty">
        <p className="report-empty__eyebrow">财务健康度报告</p>
        <p>在左侧输入股票代码（如「分析一下 600519」），报告会在这里展开。可以一次问多家公司，比如「对比一下 600519 和 000858」。</p>
      </div>
    )
  }
  return (
    <div className="report-panel">
      <p className="report-panel__eyebrow">财务健康度报告</p>
      <div className="report-grid">
        {companies.map((c) => (
          <CompanyCard key={c.ticker} company={c} />
        ))}
      </div>
    </div>
  )
}
