import { BarChart, Bar, XAxis, YAxis, Cell, ResponsiveContainer, Tooltip } from 'recharts'

const POS = '#1F6F5C'
const NEG = '#A8453F'

function num(v, suffix = '') {
  return v == null ? '—' : `${v.toFixed(2)}${suffix}`
}

function MiniBar({ data }) {
  return (
    <ResponsiveContainer width="100%" height={28 * data.length + 8}>
      <BarChart data={data} layout="vertical" margin={{ top: 4, right: 32, left: 4, bottom: 4 }}>
        <XAxis type="number" hide domain={['auto', 'auto']} />
        <YAxis
          type="category"
          dataKey="name"
          width={84}
          tick={{ fontSize: 12, fill: '#6B6760' }}
          axisLine={false}
          tickLine={false}
        />
        <Tooltip
          formatter={(v) => `${v.toFixed(1)}%`}
          contentStyle={{ fontSize: 12, borderRadius: 6 }}
          cursor={{ fill: 'transparent' }}
        />
        <Bar dataKey="value" radius={[3, 3, 3, 3]} barSize={14}>
          {data.map((d, i) => (
            <Cell key={i} fill={d.value < 0 ? NEG : POS} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}

export default function CompanyCard({ company }) {
  const hs = company.health_score || {}
  const p = hs.profitability || {}
  const s = hs.solvency || {}
  const o = hs.operations || {}
  const g = hs.growth || {}
  const c = hs.cashflow || {}

  // 同单位（小数=百分比）的指标才放进同一张图，避免雷达图/混合柱图把不同量级的数字
  // 画在同一坐标系里失真（比如"应收账款周转率"动辄上千次，跟0~1的比率没法共用一根轴）。
  const profitData = [
    { name: '净利率', value: (p.net_margin ?? 0) * 100 },
    { name: 'ROA', value: (p.roa ?? 0) * 100 },
    { name: 'ROE', value: (p.roe ?? 0) * 100 },
  ]
  const solvencyBarData = [
    { name: '资产负债率', value: (s.debt_ratio ?? 0) * 100 },
    { name: '权益比率', value: (s.equity_ratio ?? 0) * 100 },
  ]
  const growthData = [
    { name: '营收同比', value: (g.revenue_yoy ?? 0) * 100 },
    { name: '净利润同比', value: (g.net_profit_yoy ?? 0) * 100 },
    { name: 'EPS同比', value: (g.eps_yoy ?? 0) * 100 },
  ]
  const cfData = [
    { name: '现金流/净利润', value: (c.cfo_to_net_profit ?? 0) * 100 },
    { name: '现金流/营收', value: (c.cfo_to_revenue ?? 0) * 100 },
  ]

  return (
    <article className="company-card">
      <header className="company-card__head">
        <h3>
          {company.name}
          <span className="ticker">{company.ticker}</span>
        </h3>
      </header>

      <section className="dim">
        <div className="dim__label">
          盈利能力 <span className="as-of">{p.as_of || '—'}</span>
        </div>
        <MiniBar data={profitData} />
      </section>

      <section className="dim">
        <div className="dim__label">
          偿债能力 <span className="as-of">{s.as_of || '—'}</span>
        </div>
        <MiniBar data={solvencyBarData} />
        <div className="num-badge">
          流动比率<strong>{num(s.current_ratio, '×')}</strong>
        </div>
      </section>

      <section className="dim">
        <div className="dim__label">
          营运能力 <span className="as-of">{o.as_of || '—'}</span>
        </div>
        <div className="num-row">
          <div className="num-badge">
            总资产周转率<strong>{num(o.asset_turnover, '次')}</strong>
          </div>
          <div className="num-badge">
            应收账款周转率<strong>{num(o.ar_turnover, '次')}</strong>
          </div>
        </div>
      </section>

      <section className="dim">
        <div className="dim__label">
          成长能力 <span className="as-of">{g.as_of || '—'}</span>
        </div>
        <MiniBar data={growthData} />
      </section>

      <section className="dim">
        <div className="dim__label">
          现金流质量 <span className="as-of">{c.as_of || '—'}</span>
        </div>
        <MiniBar data={cfData} />
      </section>
    </article>
  )
}
