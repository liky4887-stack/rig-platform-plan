# Market check: senior Frappe owner hires vs the plan break-even

Researched Friday, December 4, 2026. Free public sources only. No spending, no outreach to anyone.

Labels: MEASURED = in a source that was opened. INFERENCE = arithmetic or reading by the researcher. OPEN = not found.

## Break-even in the plan

MEASURED (consolidated review v3.12/v3.13, section 1 and finding F1): in-house stays cheaper in every matched scenario only if each senior owner costs about $69k per person-year or less in the LOW case (plan assumes $47.5k), and about $195k in the HIGH case (plan assumes $119k).

INFERENCE: $69k/yr = $5,750/month. $47.5k = $3,960/month. $119k = $9,920/month. $195k = $16,250/month.

OPEN: the review calls the cost "fully loaded", but what the plan counts in it (benefits, housing, travel, Libya site and security cost) was not verified.

## 1. Specialist-market rate cards (vendor marketing, not offers; a ceiling check, not a quote)

- MEASURED, ECOSIRE (https://ecosire.com/blog/hire-erpnext-developer-guide, 2026-06-06): Middle East/North Africa senior (5+ yrs Frappe) $50-90/hour. India/Pakistan/Bangladesh senior $30-60/hour. Eastern Europe senior $60-100. US/UK/W. Europe senior $120-180+. Full-time dedicated senior via partner firms $4,000-6,000+/month.
- MEASURED, FOSSERP (https://fosserp.com/price-list-hrs-usd): Senior Frappe Developer $50/hour, Senior ERPNext Consultant $50/hour.
- INFERENCE: $4,000-6,000/month dedicated = $48k-72k/year, which straddles the $69k LOW break-even. At 160 h/month, $50-90/h = $8k-14.4k/month = $96k-173k/year: under the HIGH $195k line, above the LOW $69k line. A partner-supplied owner is a price to the client, not a salary, so it is not a like-for-like hire cost. Treat it as the external-ish fallback price.

## 2. Actual salary postings (MEASURED)

- India senior: rtCamp Senior Frappe/ERPNext Engineer INR 18-24 lakh/yr, source's own conversion about USD 20k-28k (https://joinsaarthi.com/jobs/rtcamp/senior-frappeerpnext-engineer/b029f3db-4728-49e6-a819-fea585aa2cce, 2026-07-05). Another rtCamp posting INR 14-18 lakh, about USD 15k-21k (https://erp-stage.rt.gw/careers/job/senior-frappe-erpnext-engineer). Stratziai Pune INR 12-20 lakh (https://cutshort.io/job/Senior-Frappe-Developer-Pune-Stratziai-NoepgscM, 2026-10-08). Kolkata 5-8 LPA (https://getmereferred.com/job-listing/senior-erpnext-frappe-developer-advanced-flyonit-kolkata-5-to-10-years-experience-6ed45e7d-6f62-4ab3-90e1-2c952c41c50a).
- India general: Glassdoor-based average ERPNext developer INR 4.35 lakh, 90th percentile INR 10.75 lakh, only 12 entries and the source says so (https://mith.tech/blog/erpnext-developer-salary-india). All far below $69k.
- Latin America remote: Super Speciosa, up to USD 2,000/month (https://remoote.app/jobs/6471886-erpnext-frappe-developer-ai-assisted-development).
- US remote (HIGH-case region): "Senior Full-Stack Architect Frappe + Vue" USD 120k-180k (https://www.jobleads.com/us/job/senior-full-stack-architect-frappe-vue-apis--united-states--e625ff8272bda9e53dbbc5e7d2a507b25). ERPNext Vue.js engineer USD 8,400-13,000 per month, about $100k-156k/yr (https://www.jobleads.com/us/job/remote-erpnext-vue-js-engineer--austin--e9f3c17468a9e01f8f8d4d79995804084).
- Egypt: Zetta "Senior Frappe Developer, Egypt candidates, fully remote, competitive USD salary", no figure (https://www.linkedin.com/posts/rama-basheer_senior-frappe-developer-activity-7472309967379718144-YZaO, 2026-06-15). Cairo posting "Senior ERPNext Developer (Frappe and AI)", salary not stated (https://joblyin.com/ar/jobs/linkedin-4485948227, 2026-11-01).
- OPEN: an actual Egypt Frappe senior salary figure.

## 3. Regional general software benchmarks (MEASURED, weaker: not Frappe-specific)

- Senior engineer fully loaded via offshore centre: Jordan $4,400/month, Egypt $3,600/month; Saudi in-house $9,800/month (https://nextwo.com/blog/jordan-egypt-saudi-developer-salary-benchmark-2026; vendor's own placement data). Annualised: Egypt about $43k, Jordan about $53k, Saudi about $118k. INFERENCE: these line up with the plan's $47.5k LOW and $119k HIGH assumptions, which suggests the two numbers are an Egypt/Jordan-style and a Gulf-style cost. The plan's actual source for them is not in the file, so this is unconfirmed.
- MENA web developer senior $3,800-6,000/month (Egypt/Morocco/Tunisia/Jordan) (https://simera.io/blog/web-developer-salaries-mena-latam-2025-guide, 2026-05-11).
- Libya local: MaxisHR lists Software Engineer senior LYD 7,800-13,500/month (https://maxishr.com/en/libya/salary-benchmarking). A LinkedIn aggregator lists "Senior Software Engineer median 105,203 LYD/year" (https://linkedin.com/company/libyatt). Another aggregator's numbers are inconsistent with these and not trusted (Python developer LD800-6k per year, https://www.spotsalary.com/python-developer-salary-in-libya-1931).
- OPEN: a sourced LYD/USD rate for Dec 2026 (no conversion done; Libya has official and parallel rates, a big swing). OPEN: whether a Libya-based senior Frappe developer exists at all. Tripoli ERP postings found are Odoo/ERP admin, not Frappe (https://ly.jobiglo.com/job-erp-officer-specialist-odoo-j-6afd16141c368aae980eee8d).

## 4. Reading against the plan (INFERENCE, researcher's judgment)

- The plan's LOW $47.5k is realistic if the owners are remote hires in Egypt, India, Pakistan or Latin America: postings of $15k-48k and rate cards of $4-6k/month sit under $69k. It is not realistic for Libya-based or Gulf-based senior hires, or a US/EU contractor.
- The risk is the "senior Frappe OWNER" profile, not salary. Framework depth (custom apps, upgrade-safe code) separates the top of the range from the bottom (mith.tech and ecosire say this). Postings at $20k-28k are titled senior but some say "0-3 years" (rtCamp). A real owner able to run a 12-rig platform plan likely lands above the median posting.
- Defensible planning band (judgment, not a sourced figure): $25k-70k/year fully remote in South Asia or Egypt; $70k-120k for Gulf-experienced or EU-based. The upper half crosses $69k.
- Costs the market postings do not include: relocation or onsite in Libya, security, visas, insurance, equipment, and a backup owner (the plan wants two). Not priced in anything found. OPEN.
- Start by February 2027: OPEN. No source gives time-to-hire. The postings above are active, which only shows demand.

## 5. What the build lead should bring Monday, December 7 (suggestion, not in the plan)

For each candidate: monthly or annual ask in USD; currency and payment route (Libya payment constraints OPEN); earliest start date; location (onsite Libya vs remote); a work sample answering "where does your code live" (custom app plus hooks.py, never edits to core erpnext/frappe); and a reference on a v15/v16 upgrade. Read each ask against $69k (LOW) and $195k (HIGH).

## 6. Not done

- Frappe forum job threads not opened (discuss.frappe.io July 27 posting is India-only remote, no figure in the excerpt).
- Frappe partner directory not checked for quote-able firms.
- No data on Libya sanctions or payment issues for hiring or paying contractors.
