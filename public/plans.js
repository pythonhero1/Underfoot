// What each plan allows. The server enforces these; the pricing page shows them.
export const PLANS = {
  solo: { name: 'Solo', price: 0, contracts: 3, people: 1, rules: false, share: false, log: false, line: 'For checking the odd contract yourself.' },
  team: { name: 'Team', price: 39, contracts: 40, people: 5, rules: true, share: true, log: false, line: 'For a business that signs things every week.' },
  firm: { name: 'Firm', price: 129, contracts: 250, people: 25, rules: true, share: true, log: true, line: 'For several offices that need a record.' } };
export const planOf = id => PLANS[id] || PLANS.solo;
