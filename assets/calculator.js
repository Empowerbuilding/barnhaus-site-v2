/* Barnhaus cost calculator — ported from Shopify store product widget (v1) */
var CALC_MODAL_HTML = "<div id=\"calc-modal\" style=\"display:none; position:fixed; inset:0; background:rgba(0,0,0,0.85); z-index:9999; overflow-y:auto; padding:20px 10px 48px;\">\n          <div style=\"max-width:780px; margin:0 auto; background:#1C1C1C; border-radius:12px; border:1px solid #333; padding:28px 24px; position:relative;\"><button onclick=\"closeCalcModal()\" style=\"position:absolute;top:14px;right:16px;background:none;border:none;color:#aaa;font-size:22px;cursor:pointer;line-height:1;\">\u00d7</button>\n\n            <h2 style=\"color:#fff;font-size:1.5rem;font-weight:700;margin:0 0 4px;\">Estimate My Build Cost</h2>\n            <p id=\"calc-plan-name\" style=\"color:#B8860B;font-size:0.9rem;margin:0 0 24px;\">The Apex | Modern Industrial Barndominium Plan</p><div id=\"calc-step-inputs\">\n              <div id=\"calc-areas\" style=\"display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;margin-bottom:18px;\">\n                <div>\n                  <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">Living SF</label>\n                  <input id=\"calc-living\" type=\"number\" min=\"0\" step=\"50\" style=\"width:100%;background:#252525;border:1px solid #444;border-radius:6px;padding:10px 12px;color:#fff;font-size:14px;box-sizing:border-box;\" oninput=\"calcUpdate()\" onfocus=\"this.select()\">\n                </div>\n                <div>\n                  <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">Patio SF</label>\n                  <input id=\"calc-patio\" type=\"number\" min=\"0\" step=\"50\" style=\"width:100%;background:#252525;border:1px solid #444;border-radius:6px;padding:10px 12px;color:#fff;font-size:14px;box-sizing:border-box;\" oninput=\"calcUpdate()\" onfocus=\"this.select()\">\n                </div>\n                <div>\n                  <label id=\"calc-garage-label\" style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">Heated Shop SF</label>\n                  <input id=\"calc-garage\" type=\"number\" min=\"0\" step=\"50\" style=\"width:100%;background:#252525;border:1px solid #444;border-radius:6px;padding:10px 12px;color:#fff;font-size:14px;box-sizing:border-box;\" oninput=\"calcUpdate()\" onfocus=\"this.select()\">\n                </div>\n                <div id=\"calc-storage-cell\" style=\"display:none;\">\n                  <label for=\"calc-storage\" style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">Storage SF</label>\n                  <input id=\"calc-storage\" type=\"number\" min=\"0\" step=\"50\" style=\"width:100%;background:#252525;border:1px solid #444;border-radius:6px;padding:10px 12px;color:#fff;font-size:14px;box-sizing:border-box;\" oninput=\"calcUpdate()\" onfocus=\"this.select()\">\n                </div>\n              </div>\n\n              <div style=\"display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:18px;\">\n                <div>\n                  <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">Bedrooms</label>\n                  <input id=\"calc-beds\" type=\"number\" min=\"1\" max=\"10\" style=\"width:100%;background:#252525;border:1px solid #444;border-radius:6px;padding:10px 12px;color:#fff;font-size:14px;box-sizing:border-box;\" oninput=\"calcUpdate()\" onfocus=\"this.select()\">\n                </div>\n                <div>\n                  <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">Bathrooms</label>\n                  <input id=\"calc-baths\" type=\"number\" min=\"1\" max=\"10\" step=\"0.5\" style=\"width:100%;background:#252525;border:1px solid #444;border-radius:6px;padding:10px 12px;color:#fff;font-size:14px;box-sizing:border-box;\" oninput=\"calcUpdate()\" onfocus=\"this.select()\">\n                </div>\n              </div><div style=\"margin-bottom:18px;\">\n                <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:8px;\">Finish Level</label>\n                <div style=\"display:flex;gap:8px;\">\n                  <button onclick=\"calcSetTier('economy')\" id=\"calc-tier-economy\" style=\"flex:1;padding:10px;border-radius:6px;border:2px solid #444;background:#252525;color:#ccc;font-size:13px;font-weight:600;cursor:pointer;text-transform:capitalize;transition:all 0.15s;\">\n                    Economy\n                  </button>\n                  <button onclick=\"calcSetTier('standard')\" id=\"calc-tier-standard\" style=\"flex:1;padding:10px;border-radius:6px;border:2px solid #444;background:#B8860B;border-color:#B8860B;color:#fff;font-size:13px;font-weight:600;cursor:pointer;text-transform:capitalize;transition:all 0.15s;\">\n                    Standard\n                  </button>\n                  <button onclick=\"calcSetTier('luxury')\" id=\"calc-tier-luxury\" style=\"flex:1;padding:10px;border-radius:6px;border:2px solid #444;background:#252525;color:#ccc;font-size:13px;font-weight:600;cursor:pointer;text-transform:capitalize;transition:all 0.15s;\">\n                    Luxury\n                  </button>\n                </div>\n              </div><div style=\"margin-bottom:18px;\">\n                <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">Foundation</label>\n                <select id=\"calc-foundation\" onchange=\"calcUpdate()\" style=\"width:100%;background:#252525;border:1px solid #444;border-radius:6px;padding:10px 12px;color:#fff;font-size:14px;\">\n                  <option value=\"slab\">Concrete Slab</option>\n                  <option value=\"crawl\">Crawl Space (+8%)</option>\n                  <option value=\"basement\">Full Basement (+20%)</option>\n                </select>\n              </div><div style=\"margin-bottom:24px;\">\n                <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">Nearest City</label>\n                <select id=\"calc-location\" onchange=\"calcUpdate()\" style=\"width:100%;background:#252525;border:1px solid #444;border-radius:6px;padding:10px 12px;color:#fff;font-size:14px;\">\n                <option value=\"san-antonio\">San Antonio, TX</option><option value=\"houston\">Houston, TX</option><option value=\"dallas\">Dallas, TX</option><option value=\"austin\">Austin, TX</option><option value=\"oklahoma-city\">Oklahoma City, OK</option><option value=\"tulsa\">Tulsa, OK</option><option value=\"little-rock\">Little Rock, AR</option><option value=\"new-york\">New York City, NY</option><option value=\"boston\">Boston, MA</option><option value=\"philadelphia\">Philadelphia, PA</option><option value=\"pittsburgh\">Pittsburgh, PA</option><option value=\"miami\">Miami, FL</option><option value=\"atlanta\">Atlanta, GA</option><option value=\"nashville\">Nashville, TN</option><option value=\"charlotte\">Charlotte, NC</option><option value=\"orlando\">Orlando, FL</option><option value=\"tampa\">Tampa, FL</option><option value=\"los-angeles\">Los Angeles, CA</option><option value=\"san-francisco\">San Francisco, CA</option><option value=\"san-diego\">San Diego, CA</option><option value=\"seattle\">Seattle, WA</option><option value=\"portland\">Portland, OR</option><option value=\"boise\">Boise, ID</option><option value=\"chicago\">Chicago, IL</option><option value=\"minneapolis\">Minneapolis, MN</option><option value=\"detroit\">Detroit, MI</option><option value=\"indianapolis\">Indianapolis, IN</option><option value=\"columbus\">Columbus, OH</option><option value=\"kansas-city\">Kansas City, MO</option><option value=\"phoenix\">Phoenix, AZ</option><option value=\"las-vegas\">Las Vegas, NV</option><option value=\"albuquerque\">Albuquerque, NM</option><option value=\"el-paso\">El Paso, TX</option><option value=\"denver\">Denver, CO</option><option value=\"salt-lake-city\">Salt Lake City, UT</option><option value=\"reno\">Reno, NV</option></select>\n              </div><div id=\"calc-preview-owner\" style=\"display:none;\">$543,070</div>\n              <div id=\"calc-preview-gc\" style=\"display:none;\">$640,823</div>\n              <div id=\"calc-preview-savings\" style=\"display:none;\">$97,753</div><div style=\"margin-bottom:18px;\">\n                <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">\n                  Sustainability Score: <span id=\"calc-sustain-val\" style=\"color:#B8860B;\">5</span>/10\n                  <span id=\"sustain-info-btn\" onclick=\"document.getElementById('sustain-tooltip').style.display=document.getElementById('sustain-tooltip').style.display==='none'?'block':'none'\" style=\"display:inline-flex;align-items:center;justify-content:center;width:16px;height:16px;border-radius:50%;border:1px solid #666;color:#999;font-size:11px;font-weight:700;cursor:pointer;margin-left:6px;vertical-align:middle;\">i</span>\n                </label>\n                <div id=\"sustain-tooltip\" style=\"display:none;background:#1a1a1a;border:1px solid #444;border-radius:6px;padding:10px 12px;margin-bottom:8px;color:#aaa;font-size:12px;line-height:1.5;\">\n                  Reflects how green and energy-efficient your build is. Higher scores add features like solar prep, spray foam insulation, high-efficiency HVAC, rainwater harvesting, and energy-star appliances. Each point above 5 adds ~2% to your build cost.\n                </div>\n                <input id=\"calc-sustain\" type=\"range\" min=\"1\" max=\"10\" value=\"5\" oninput=\"document.getElementById('calc-sustain-val').textContent=this.value; calcUpdate();\" style=\"width:100%;accent-color:#B8860B;cursor:pointer;\">\n                <div style=\"display:flex;justify-content:space-between;color:#666;font-size:11px;margin-top:4px;\">\n                  <span>Basic (1)</span><span>Maximum (10)</span>\n                </div>\n                <p style=\"color:#666;font-size:11px;margin-top:4px;\">+2% cost per point above 5. Solar prep, advanced insulation, energy-efficient systems.</p>\n              </div><div style=\"margin-bottom:24px;\">\n                <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:8px;\">Property Grade (Slope)</label>\n                <div style=\"display:flex;flex-direction:column;gap:8px;\">\n                  <label style=\"display:flex;align-items:center;gap:10px;cursor:pointer;background:#252525;padding:10px 12px;border-radius:6px;border:1px solid #444;\">\n                    <input type=\"radio\" name=\"calc-grade\" value=\"1.0\" checked=\"\" style=\"accent-color:#B8860B;\" onchange=\"calcUpdate()\">\n                    <span style=\"color:#ccc;font-size:13px;\"><strong style=\"color:#fff;\">Flat</strong> \u2014 Level lot, no grading needed</span>\n                  </label>\n                  <label style=\"display:flex;align-items:center;gap:10px;cursor:pointer;background:#252525;padding:10px 12px;border-radius:6px;border:1px solid #444;\">\n                    <input type=\"radio\" name=\"calc-grade\" value=\"1.05\" style=\"accent-color:#B8860B;\" onchange=\"calcUpdate()\">\n                    <span style=\"color:#ccc;font-size:13px;\"><strong style=\"color:#fff;\">Slight Grade</strong> \u2014 Minor slope, minimal grading (+5%)</span>\n                  </label>\n                  <label style=\"display:flex;align-items:center;gap:10px;cursor:pointer;background:#252525;padding:10px 12px;border-radius:6px;border:1px solid #444;\">\n                    <input type=\"radio\" name=\"calc-grade\" value=\"1.12\" style=\"accent-color:#B8860B;\" onchange=\"calcUpdate()\">\n                    <span style=\"color:#ccc;font-size:13px;\"><strong style=\"color:#fff;\">Moderate Grade</strong> \u2014 Noticeable slope, retaining walls likely (+12%)</span>\n                  </label>\n                  <label style=\"display:flex;align-items:center;gap:10px;cursor:pointer;background:#252525;padding:10px 12px;border-radius:6px;border:1px solid #444;\">\n                    <input type=\"radio\" name=\"calc-grade\" value=\"1.22\" style=\"accent-color:#B8860B;\" onchange=\"calcUpdate()\">\n                    <span style=\"color:#ccc;font-size:13px;\"><strong style=\"color:#fff;\">Steep Grade</strong> \u2014 Heavy grading, significant site work (+22%)</span>\n                  </label>\n                </div>\n              </div><p style=\"color:#fff;font-size:15px;font-weight:700;margin:0 0 16px;padding-left:12px;border-left:2px solid #B8860B;\">Tell us about your project</p>\n              <div style=\"margin-bottom:24px;\">\n                <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:8px;\">What are you planning to build?</label>\n                <div style=\"display:flex;flex-wrap:wrap;gap:8px;\">\n                  <button type=\"button\" onclick=\"calcRouteSet('project_type','custom_home',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Custom home</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('project_type','barndominium',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Barndominium</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('project_type','shop_garage',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Shop / garage</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('project_type','unsure',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Not sure</button>\n                </div>\n              </div>\n              <div style=\"margin-bottom:24px;\">\n                <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:8px;\">Where are you in your project?</label>\n                <div style=\"display:flex;flex-wrap:wrap;gap:8px;\">\n                  <button type=\"button\" onclick=\"calcRouteSet('project_stage','gathering_ideas',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Just gathering ideas</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('project_stage','concept_budget',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Need a concept &amp; budget study</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('project_stage','ready_for_bid',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Have plans \u2014 ready to bid</button>\n                </div>\n              </div>\n              <div style=\"margin-bottom:24px;\">\n                <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:8px;\">What's your budget range (roughly)?</label>\n                <div style=\"display:flex;flex-wrap:wrap;gap:8px;\">\n                  <button type=\"button\" onclick=\"calcRouteSet('budget_range','under_150k',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Under $150k</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('budget_range','150_300k',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">$150\u2013300k</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('budget_range','300_600k',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">$300\u2013600k</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('budget_range','600k_1m',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">$600k\u2013$1M</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('budget_range','1m_3m',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">$1M\u2013$3M</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('budget_range','3m_plus',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">$3M+</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('budget_range','unsure',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Not sure</button>\n                </div>\n              </div>\n              <div id=\"calc-kit-offer\" style=\"display:none;background:#B8860B18;border:1px solid #B8860B55;border-radius:8px;padding:14px;margin-bottom:24px;\">\n                <p style=\"color:#ccc;font-size:13px;margin:0 0 6px;\">\ud83d\udca1 <strong style=\"color:#fff;\">Steel building kits can stretch your budget a lot further</strong> \u2014 many of our barndominium and shop customers go this route.</p>\n                <p style=\"color:#888;font-size:12px;margin:0 0 10px;\">Want us to connect you with kit suppliers?</p>\n                <div style=\"display:flex;gap:8px;\">\n                  <button type=\"button\" onclick=\"calcRouteKit(true)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Yes, connect me</button>\n                  <button type=\"button\" onclick=\"calcRouteKit(false)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">No thanks</button>\n                </div>\n              </div>\n              <div style=\"margin-bottom:24px;\">\n                <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:8px;\">How will you finance your build?</label>\n                <div style=\"display:flex;flex-wrap:wrap;gap:8px;\">\n                  <button type=\"button\" onclick=\"calcRouteSet('financing_status','cash',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Cash</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('financing_status','approved',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Already approved</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('financing_status','needs_help',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Help me find financing</button>\n                </div>\n              </div>\n              <div style=\"margin-bottom:24px;\">\n                <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:8px;\">Do you have your land?</label>\n                <div style=\"display:flex;flex-wrap:wrap;gap:8px;\">\n                  <button type=\"button\" onclick=\"calcRouteSet('land_status','owned',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Own it</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('land_status','under_contract',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Under contract</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('land_status','looking',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Still looking</button>\n                </div>\n              </div>\n              <div style=\"margin-bottom:24px;\">\n                <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:8px;\">When are you hoping to build?</label>\n                <div style=\"display:flex;flex-wrap:wrap;gap:8px;\">\n                  <button type=\"button\" onclick=\"calcRouteSet('timeline','0_3mo',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">0\u20133 months</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('timeline','3_12mo',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">3\u201312 months</button>\n                  <button type=\"button\" onclick=\"calcRouteSet('timeline','exploring',this)\" style=\"padding:8px 14px;background:#252525;border:1px solid #3A3A3A;border-radius:6px;color:#d1d5db;font-size:13px;font-weight:500;cursor:pointer;\">Just exploring</button>\n                </div>\n              </div>\n              <button onclick=\"calcNextStep()\" style=\"width:100%;padding:14px;background:linear-gradient(135deg,#B8860B,#DAA520);border:none;border-radius:6px;color:#fff;font-size:15px;font-weight:700;cursor:pointer;\">\n                Get My Full Estimate \u2192\n              </button>\n            </div><div id=\"calc-step-form\" style=\"display:none;\">\n              <div style=\"background:#B8860B1a;border:1px solid #B8860B55;border-radius:8px;padding:14px;margin-bottom:20px;\">\n                <p style=\"color:#DAA520;font-size:13px;font-weight:600;margin:0;\">\ud83d\udcca Your estimate is ready! Fill in your info to see the full breakdown.</p>\n              </div>\n\n              <div style=\"display:flex;flex-direction:column;gap:14px;\">\n                <div>\n                  <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">Full Name *</label>\n                  <input id=\"calc-name\" type=\"text\" placeholder=\"Your full name\" style=\"width:100%;background:#252525;border:1px solid #444;border-radius:6px;padding:10px 12px;color:#fff;font-size:14px;box-sizing:border-box;\">\n                </div>\n                <div>\n                  <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">Email Address *</label>\n                  <input id=\"calc-email\" type=\"email\" placeholder=\"your@email.com\" style=\"width:100%;background:#252525;border:1px solid #444;border-radius:6px;padding:10px 12px;color:#fff;font-size:14px;box-sizing:border-box;\">\n                </div>\n                <div>\n                  <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">Phone Number *</label>\n                  <input id=\"calc-phone\" type=\"tel\" placeholder=\"(555) 123-4567\" style=\"width:100%;background:#252525;border:1px solid #444;border-radius:6px;padding:10px 12px;color:#fff;font-size:14px;box-sizing:border-box;\">\n                  <label style=\"display:flex;align-items:flex-start;gap:8px;margin-top:8px;cursor:pointer;\">\n                    <input type=\"checkbox\" id=\"calc-sms-consent\" style=\"margin-top:2px;accent-color:#B8860B;flex-shrink:0;\">\n                    <span style=\"color:#666;font-size:11px;line-height:1.4;\">I agree to receive texts and calls from Barnhaus Steel Builders about my project, using automated technology. Msg frequency varies. Reply STOP to opt out, HELP for help.</span>\n                  </label>\n                </div>\n                <div>\n                  <label style=\"color:#ccc;font-size:13px;font-weight:600;display:block;margin-bottom:6px;\">Project Details (Optional)</label>\n                  <textarea id=\"calc-message\" rows=\"3\" placeholder=\"Timeline, questions, special requirements...\" style=\"width:100%;background:#252525;border:1px solid #444;border-radius:6px;padding:10px 12px;color:#fff;font-size:14px;box-sizing:border-box;resize:vertical;\"></textarea>\n                </div>\n              </div>\n\n              <div id=\"calc-form-error\" style=\"display:none;background:#7f1d1d33;border:1px solid #ef444455;border-radius:6px;padding:10px 14px;margin-top:14px;\">\n                <p style=\"color:#f87171;font-size:13px;margin:0;\" id=\"calc-form-error-msg\"></p>\n              </div>\n\n              <div style=\"display:flex;gap:10px;margin-top:20px;\">\n                <button onclick=\"calcBackStep()\" style=\"padding:12px 20px;background:none;border:1px solid #444;border-radius:6px;color:#aaa;font-size:14px;cursor:pointer;\">\n                  \u2190 Back\n                </button>\n                <button onclick=\"calcSubmit()\" id=\"calc-submit-btn\" style=\"flex:1;padding:14px;background:linear-gradient(135deg,#B8860B,#DAA520);border:none;border-radius:6px;color:#fff;font-size:15px;font-weight:700;cursor:pointer;\">\n                  Get Instant Estimate\n                </button>\n              </div>\n              <p style=\"color:#666;font-size:11px;text-align:center;margin:10px 0 0;\">By submitting, you agree to our Terms of Service and Privacy Policy. If we connect you with a provider, we may be compensated.</p>\n            </div><div id=\"calc-step-results\" style=\"display:none;\">\n              <div style=\"background:#14532d33;border:1px solid #22c55e55;border-radius:8px;padding:14px;margin-bottom:20px;\">\n                <p id=\"calc-results-thanks\" style=\"color:#4ade80;font-size:13px;font-weight:600;margin:0;\">\u2705 Your estimate is ready!</p>\n              </div>\n\n              <div style=\"display:flex;flex-direction:column;gap:12px;margin-bottom:20px;\">\n                <div style=\"background:linear-gradient(135deg,#B8860B22,#DAA52022);border:1px solid #B8860B44;border-radius:8px;padding:16px;\">\n                  <div style=\"color:#aaa;font-size:12px;margin-bottom:4px;\">Owner-Builder Cost</div>\n                  <div id=\"res-owner\" style=\"color:#DAA520;font-size:1.8rem;font-weight:700;\"></div>\n                  <div style=\"color:#999;font-size:12px;margin-top:4px;\">With our Blueprint &amp; Roadmap system</div>\n                </div>\n                <div style=\"background:#25252588;border:1px solid #333;border-radius:8px;padding:16px;\">\n                  <div style=\"color:#aaa;font-size:12px;margin-bottom:4px;\">General Contractor Cost</div>\n                  <div id=\"res-gc\" style=\"color:#fff;font-size:1.4rem;font-weight:600;\"></div>\n                  <div style=\"color:#999;font-size:12px;margin-top:4px;\">Includes 18% contractor markup</div>\n                </div>\n                <div style=\"background:#14532d22;border:1px solid #22c55e44;border-radius:8px;padding:16px;\">\n                  <div style=\"color:#aaa;font-size:12px;margin-bottom:4px;\">Your Potential Savings</div>\n                  <div id=\"res-savings\" style=\"color:#4ade80;font-size:1.4rem;font-weight:600;\"></div>\n                  <div id=\"res-savings-pct\" style=\"color:#86efac;font-size:12px;margin-top:4px;\"></div>\n                </div>\n              </div><div style=\"border-top:1px solid #333;padding-top:16px;margin-bottom:20px;\">\n                <h4 style=\"color:#fff;font-size:14px;font-weight:600;margin:0 0 12px;\">Project Breakdown</h4>\n                <div id=\"res-breakdown\" style=\"display:flex;flex-direction:column;gap:8px;font-size:13px;\"></div>\n              </div>\n\n              <a href=\"https://crm.empowerbuilding.ai/book/30-minute-consultation?source=shopify_store\" target=\"_blank\" style=\"display:block;width:100%;padding:14px;background:linear-gradient(135deg,#B8860B,#DAA520);border-radius:6px;color:#fff;font-size:15px;font-weight:700;text-align:center;text-decoration:none;box-sizing:border-box;\">\n                Schedule Free Consultation \u2192\n              </a>\n              <p style=\"color:#666;font-size:12px;text-align:center;margin:10px 0 0;\">Free consultation \u2022 No obligation \u2022 Fast response</p>\n            </div>\n\n          </div>\n        </div>";
// ── Data ──────────────────────────────────────────────────────────────
        var CALC_CITIES = [
          {id:"san-antonio",name:"San Antonio, TX",m:1.0},
          {id:"houston",name:"Houston, TX",m:1.15},
          {id:"dallas",name:"Dallas, TX",m:1.12},
          {id:"austin",name:"Austin, TX",m:1.18},
          {id:"oklahoma-city",name:"Oklahoma City, OK",m:0.95},
          {id:"tulsa",name:"Tulsa, OK",m:0.92},
          {id:"little-rock",name:"Little Rock, AR",m:0.90},
          {id:"new-york",name:"New York City, NY",m:2.4},
          {id:"boston",name:"Boston, MA",m:2.1},
          {id:"philadelphia",name:"Philadelphia, PA",m:1.8},
          {id:"pittsburgh",name:"Pittsburgh, PA",m:1.4},
          {id:"miami",name:"Miami, FL",m:1.5},
          {id:"atlanta",name:"Atlanta, GA",m:1.25},
          {id:"nashville",name:"Nashville, TN",m:1.2},
          {id:"charlotte",name:"Charlotte, NC",m:1.18},
          {id:"orlando",name:"Orlando, FL",m:1.3},
          {id:"tampa",name:"Tampa, FL",m:1.28},
          {id:"los-angeles",name:"Los Angeles, CA",m:2.2},
          {id:"san-francisco",name:"San Francisco, CA",m:2.5},
          {id:"san-diego",name:"San Diego, CA",m:2.0},
          {id:"seattle",name:"Seattle, WA",m:2.0},
          {id:"portland",name:"Portland, OR",m:1.8},
          {id:"boise",name:"Boise, ID",m:1.3},
          {id:"chicago",name:"Chicago, IL",m:1.7},
          {id:"minneapolis",name:"Minneapolis, MN",m:1.5},
          {id:"detroit",name:"Detroit, MI",m:1.2},
          {id:"indianapolis",name:"Indianapolis, IN",m:1.1},
          {id:"columbus",name:"Columbus, OH",m:1.12},
          {id:"kansas-city",name:"Kansas City, MO",m:1.05},
          {id:"phoenix",name:"Phoenix, AZ",m:1.3},
          {id:"las-vegas",name:"Las Vegas, NV",m:1.35},
          {id:"albuquerque",name:"Albuquerque, NM",m:1.1},
          {id:"el-paso",name:"El Paso, TX",m:0.95},
          {id:"denver",name:"Denver, CO",m:1.6},
          {id:"salt-lake-city",name:"Salt Lake City, UT",m:1.4},
          {id:"reno",name:"Reno, NV",m:1.45}
        ];

        var CALC_FACTORS = {
          economy:  {bedroom:8000,  bathroom:6000,  garage:45, living:85,  patio:25},
          standard: {bedroom:12000, bathroom:9000,  garage:60, living:110, patio:35},
          luxury:   {bedroom:18000, bathroom:15000, garage:85, living:150, patio:50}
        };
        var CALC_FOUNDATION = {slab:1.0, crawl:1.08, basement:1.2};
        var CALC_MARKUP = 0.18;

        var calcTier = 'standard';
        var calcPlanData = null;

        // ── Init (dev-site port) ─────────────────────────────────────────────
        (function(){
          var wrap = document.createElement('div');
          wrap.innerHTML = CALC_MODAL_HTML;
          document.body.appendChild(wrap.firstElementChild);
          var sel = document.getElementById('calc-location');
          if (sel && !sel.options.length){
            CALC_CITIES.forEach(function(c){
              var o = document.createElement('option');
              o.value = c.id; o.text = c.name;
              sel.appendChild(o);
            });
          }
          var key = (window.BH_CALC_PLAN && window.BH_CALC_PLAN.key) || '';
          var planTitle = (window.BH_CALC_PLAN && window.BH_CALC_PLAN.title) || 'Your Plan';
          document.getElementById('calc-plan-name').textContent = planTitle;
          calcPlanData = (typeof FLOOR_PLANS_DATA !== 'undefined') ? (FLOOR_PLANS_DATA[key] || null) : null;
          if(calcPlanData){
            document.getElementById('calc-living').value  = calcPlanData.area   || 0;
            document.getElementById('calc-patio').value   = calcPlanData.patio  || 0;
            document.getElementById('calc-garage').value  = calcPlanData.garage || 0;
            calcShowStorage(calcPlanData.storage || 0);
            document.getElementById('calc-beds').value    = calcPlanData.beds   || 3;
            document.getElementById('calc-baths').value   = calcPlanData.baths  || 2;
            if(calcPlanData.garageType){
              document.getElementById('calc-garage-label').textContent = calcPlanData.garageType + ' SF';
            }
          } else {
            document.getElementById('calc-living').value = 2000;
            document.getElementById('calc-patio').value  = 200;
            document.getElementById('calc-garage').value = 800;
            calcShowStorage(0);
            document.getElementById('calc-beds').value   = 3;
            document.getElementById('calc-baths').value  = 2;
          }
          calcSetTier('standard');
          calcUpdate();
        })();

        // ── Helpers ───────────────────────────────────────────────────────────
        // Storage is priced at the shop rate (Mitch, 12/29/26). A plan with a storage figure
        // gets a Storage box of its own; the other plans see no such box.
        function calcShowStorage(sqft){
          var cell = document.getElementById('calc-storage-cell');
          var grid = document.getElementById('calc-areas');
          if(!cell || !grid) return;
          document.getElementById('calc-storage').value = sqft || 0;
          cell.style.display = sqft > 0 ? '' : 'none';
          grid.style.gridTemplateColumns = sqft > 0 ? '1fr 1fr' : '';
        }

        function calcFmt(n){
          return '$' + Math.round(n).toLocaleString('en-US');
        }

        function calcCompute(){
          var living  = parseFloat(document.getElementById('calc-living').value)  || 0;
          var patio   = parseFloat(document.getElementById('calc-patio').value)   || 0;
          var garage  = parseFloat(document.getElementById('calc-garage').value)  || 0;
          var stInp   = document.getElementById('calc-storage');
          var storage = stInp ? (parseFloat(stInp.value) || 0) : 0;
          var beds    = parseFloat(document.getElementById('calc-beds').value)    || 0;
          var baths   = parseFloat(document.getElementById('calc-baths').value)   || 0;
          var fndKey  = document.getElementById('calc-foundation').value;
          var locId   = document.getElementById('calc-location').value;
          var sustain = parseFloat(document.getElementById('calc-sustain').value) || 5;
          var gradeEl = document.querySelector('input[name="calc-grade"]:checked');
          var grade   = gradeEl ? parseFloat(gradeEl.value) : 1.0;
          var f = CALC_FACTORS[calcTier];
          var base = (beds*f.bedroom) + (baths*f.bathroom) + (living*f.living) + (garage*f.garage) + (storage*f.garage) + (patio*f.patio);
          base *= CALC_FOUNDATION[fndKey] || 1.0;
          base *= grade;
          var sustainBonus = Math.max(0, (sustain - 5) * 0.02);
          base *= (1 + sustainBonus);
          var city = CALC_CITIES.find(function(c){return c.id===locId;});
          base *= city ? city.m : 1.0;
          var gradeLabel = gradeEl ? gradeEl.closest('label').querySelector('strong').textContent : 'Flat';
          return {owner: base, gc: base*(1+CALC_MARKUP), living:living, patio:patio, garage:garage, storage:storage, beds:beds, baths:baths, f:f, city:city, sustain:sustain, grade:grade, gradeLabel:gradeLabel};
        }

        function calcUpdate(){
          var r = calcCompute();
          document.getElementById('calc-preview-owner').textContent   = calcFmt(r.owner);
          document.getElementById('calc-preview-gc').textContent      = calcFmt(r.gc);
          document.getElementById('calc-preview-savings').textContent = calcFmt(r.gc - r.owner);
        }

        function calcSetTier(t){
          calcTier = t;
          ['economy','standard','luxury'].forEach(function(x){
            var btn = document.getElementById('calc-tier-'+x);
            if(x===t){
              btn.style.background='#B8860B'; btn.style.borderColor='#B8860B'; btn.style.color='#fff';
            } else {
              btn.style.background='#252525'; btn.style.borderColor='#444'; btn.style.color='#ccc';
            }
          });
          calcUpdate();
        }

        // Attribution collector — catalog PDPs never load CRMTracking, so read
        // URL params, the bh_* stashes (set by the booking script at page load),
        // and the Meta pixel cookies. Mirrors openBookModal attribution. 12/3/26.
        function calcAttr(){
          try {
            var qp = new URLSearchParams(location.search);
            var ck = function(n){ var m = document.cookie.match(new RegExp('(^|;\\s*)'+n+'=([^;]+)')); return m ? decodeURIComponent(m[2]) : ''; };
            var o = {
              fbclid: qp.get('fbclid') || localStorage.getItem('bh_fbclid') || '',
              fbp: ck('_fbp'),
              fbc: ck('_fbc'),
              anon: ck('bh_anon_id')
            };
            ['utm_source','utm_medium','utm_campaign','utm_content','utm_term'].forEach(function(k){
              var v = qp.get(k) || sessionStorage.getItem('bh_'+k);
              if (v) o[k] = v;
            });
            return o;
          } catch(e) { return { fbclid:'', fbp:'', fbc:'', anon:'' }; }
        }
        function openCalcModal(){
          document.getElementById('calc-modal').style.display = 'block';
          document.body.style.overflow = 'hidden';
          document.body.classList.add('bh-overlay-open');
          try {
            var bl = document.querySelector('#calc-modal a[href*="book/30-minute-consultation"]');
            if (bl) {
              var u = new URL(bl.href);
              var a = calcAttr();
              if (window.BH_CALC_PLAN && window.BH_CALC_PLAN.key) { u.searchParams.set('source', 'plan_' + window.BH_CALC_PLAN.key + '_calc'); u.searchParams.set('plan', window.BH_CALC_PLAN.title || ''); }
              if (a.fbclid) u.searchParams.set('fbclid', a.fbclid);
              if (a.fbp) u.searchParams.set('fbp', a.fbp);
              if (a.fbc) u.searchParams.set('fbc', a.fbc);
              ['utm_source','utm_medium','utm_campaign','utm_content','utm_term'].forEach(function(k){ if (a[k]) u.searchParams.set(k, a[k]); });
              bl.href = u.href;
            }
          } catch(e) {}
          calcUpdate();
        }
        function closeCalcModal(){
          document.getElementById('calc-modal').style.display = 'none';
          document.body.style.overflow = '';
          document.body.classList.remove('bh-overlay-open');
        }

        var calcRouting = { project_type: '', project_stage: '', financing_status: '', land_status: '', budget_range: '', timeline: '', kit: false };
        function calcRouteSet(key, val, btn){
          calcRouting[key] = val;
          var wrap = btn.parentElement;
          for (var i = 0; i < wrap.children.length; i++) {
            var b = wrap.children[i];
            if (!b.dataset.label) b.dataset.label = b.textContent.trim();
            b.style.background = '#252525';
            b.style.borderColor = '#3A3A3A';
            b.style.color = '#d1d5db';
            b.style.fontWeight = '500';
            b.style.boxShadow = 'none';
            b.textContent = b.dataset.label;
          }
          if (!btn.dataset.label) btn.dataset.label = btn.textContent.trim();
          btn.style.background = 'linear-gradient(135deg,#DAA520,#B8860B)';
          btn.style.borderColor = '#DAA520';
          btn.style.color = '#fff';
          btn.style.fontWeight = '700';
          btn.style.boxShadow = '0 0 0 2px rgba(218,165,32,0.4)';
          btn.textContent = '\u2713 ' + btn.dataset.label;
          calcKitOfferUpdate();
        }
        function calcRouteKit(yes){
          calcRouting.kit = yes;
          var btns = document.getElementById('calc-kit-offer').querySelectorAll('button');
          for (var i = 0; i < btns.length; i++) {
            var b = btns[i];
            if (!b.dataset.label) b.dataset.label = b.textContent.trim();
            b.style.background = '#252525'; b.style.borderColor = '#3A3A3A'; b.style.color = '#d1d5db'; b.style.fontWeight = '500'; b.style.boxShadow = 'none';
            b.textContent = b.dataset.label;
          }
          var chosen = yes ? btns[0] : btns[1];
          chosen.style.background = 'linear-gradient(135deg,#DAA520,#B8860B)';
          chosen.style.borderColor = '#DAA520'; chosen.style.color = '#fff'; chosen.style.fontWeight = '700';
          chosen.style.boxShadow = '0 0 0 2px rgba(218,165,32,0.4)';
          chosen.textContent = '\u2713 ' + chosen.dataset.label;
        }
        function calcKitEligible(){
          return calcRouting.budget_range === 'under_150k' || calcRouting.budget_range === '150_300k' || calcRouting.project_type === 'shop_garage' || calcRouting.project_type === 'barndominium';
        }
        function calcKitOfferUpdate(){
          var el = document.getElementById('calc-kit-offer');
          if (!el) return;
          if (calcKitEligible()) { el.style.display = 'block'; }
          else {
            el.style.display = 'none'; calcRouting.kit = false;
            var btns = el.querySelectorAll('button');
            for (var i = 0; i < btns.length; i++) {
              var b = btns[i];
              if (b.dataset.label) { b.style.background='#252525'; b.style.borderColor='#3A3A3A'; b.style.color='#d1d5db'; b.style.fontWeight='500'; b.style.boxShadow='none'; b.textContent = b.dataset.label; }
            }
          }
        }
        function calcNextStep(){
          document.getElementById('calc-step-inputs').style.display = 'none';
          document.getElementById('calc-step-form').style.display   = 'block';
        }
        function calcBackStep(){
          document.getElementById('calc-step-form').style.display   = 'none';
          document.getElementById('calc-step-inputs').style.display = 'block';
        }

        function calcSubmit(){
          var name  = document.getElementById('calc-name').value.trim();
          var email = document.getElementById('calc-email').value.trim();
          var phone = document.getElementById('calc-phone').value.trim();
          var stage = calcRouting.project_stage || '';
          var msg   = document.getElementById('calc-message').value.trim();
          var errEl = document.getElementById('calc-form-error');
          var errMsg= document.getElementById('calc-form-error-msg');

          if(!name||!email||!phone){
            errMsg.textContent = 'Please fill in your name, email, and phone number.';
            errEl.style.display='block'; return;
          }
          if(!/\S+@\S+\.\S+/.test(email)){
            errMsg.textContent = 'Please enter a valid email address.';
            errEl.style.display='block'; return;
          }
          errEl.style.display='none';

          var btn = document.getElementById('calc-submit-btn');
          btn.textContent = 'Sending...'; btn.disabled = true;

          var r = calcCompute();
          var city = CALC_CITIES.find(function(c){return c.id===document.getElementById('calc-location').value;});

          // Compute all 3 tiers for full payload match (same as Barnhaus website)
          var savedTier = calcTier;
          calcTier = 'economy'; var re = calcCompute();
          calcTier = 'standard'; var rs = calcCompute();
          calcTier = 'luxury'; var rl = calcCompute();
          calcTier = savedTier;

          var fndVal = document.getElementById('calc-foundation').value;
          var locVal = document.getElementById('calc-location').value;
          var sustainVal = parseFloat(document.getElementById('calc-sustain').value) || 5;
          var gradeEl = document.querySelector('input[name="calc-grade"]:checked');
          var gradeLabel = gradeEl ? gradeEl.closest('label').querySelector('strong').textContent : 'Flat';
          var totalSqft = r.living + r.patio + r.garage + r.storage;

          var payload = {
            // Identity
            name: name, email: email, phone: phone,
            message: msg, project_stage: stage,
            // Lead routing + consent (lead monetization)
            project_type: calcRouting.project_type,
            financing_status: calcRouting.financing_status || undefined,
            land_status: calcRouting.land_status || undefined,
            budget_range: calcRouting.budget_range,
            timeline: calcRouting.timeline,
            consent_sms: !!document.getElementById('calc-sms-consent').checked,
            consent_lender: calcRouting.financing_status === 'needs_help',
            consent_kit: calcKitEligible() && calcRouting.kit,
            consent_realtor: calcRouting.land_status === 'looking',
            consent_builder: false,
            consent_captured_at: (document.getElementById('calc-sms-consent').checked || calcRouting.financing_status === 'needs_help' || (calcKitEligible() && calcRouting.kit) || calcRouting.land_status === 'looking') ? new Date().toISOString() : undefined,
            consent_source_url: window.location.href,
            consent_text_version: 'v1',
            // Dimensions
            bedrooms: r.beds, bathrooms: r.baths,
            living_space: r.living, patio_space: r.patio, garage_space: r.garage, storage_space: r.storage,
            total_square_footage: totalSqft,
            // Location
            location: locVal,
            location_name: city ? city.name : '',
            location_multiplier: city ? city.m : 1.0,
            // Build options
            foundation_type: fndVal,
            roof_pitch: 'standard',
            interior_finish: calcTier,
            selected_tier: calcTier,
            sustainability_score: sustainVal,
            property_grade: gradeEl ? gradeEl.value : '1.0',
            property_grade_label: gradeLabel,
            // Economy costs
            economy_owner_cost: Math.round(re.owner),
            economy_contractor_cost: Math.round(re.gc),
            economy_savings: Math.round(re.gc - re.owner),
            economy_savings_percent: Math.round((1 - re.owner/re.gc)*100),
            // Standard costs
            standard_owner_cost: Math.round(rs.owner),
            standard_contractor_cost: Math.round(rs.gc),
            standard_savings: Math.round(rs.gc - rs.owner),
            standard_savings_percent: Math.round((1 - rs.owner/rs.gc)*100),
            // Luxury costs
            luxury_owner_cost: Math.round(rl.owner),
            luxury_contractor_cost: Math.round(rl.gc),
            luxury_savings: Math.round(rl.gc - rl.owner),
            luxury_savings_percent: Math.round((1 - rl.owner/rl.gc)*100),
            // Cost per sqft
            cost_per_sqft_economy: totalSqft > 0 ? Math.round(re.owner/totalSqft) : 0,
            cost_per_sqft_standard: totalSqft > 0 ? Math.round(rs.owner/totalSqft) : 0,
            cost_per_sqft_luxury: totalSqft > 0 ? Math.round(rl.owner/totalSqft) : 0,
            // Summary
            project_summary: r.beds+'BR/'+r.baths+'BA • '+totalSqft+' sq ft'+(r.storage > 0 ? ' (incl. '+r.storage+' SF storage)' : '')+' • '+(city ? city.name : ''),
            // Shopify-specific
            plan_handle: ((window.BH_CALC_PLAN && window.BH_CALC_PLAN.key) || ''),
            plan_title: ((window.BH_CALC_PLAN && window.BH_CALC_PLAN.title) || ''),
            // Meta / tracking
            form_type: 'Cost Calculator - Complete Data',
            source: 'plan_page_cost_calc',
            page_url: window.location.href,
            timestamp: new Date().toISOString(),
            anonymous_id: window.CRMTracking?.getVisitorId() || calcAttr().anon || '',
            fbclid: window.CRMTracking?.getFbclid() || calcAttr().fbclid || '',
            fbp: (window.CRMTracking?.getFacebookCookies() || {}).fbp || calcAttr().fbp || '',
            fbc: (window.CRMTracking?.getFacebookCookies() || {}).fbc || calcAttr().fbc || '',
            utm_source: calcAttr().utm_source || '',
            utm_medium: calcAttr().utm_medium || '',
            utm_campaign: calcAttr().utm_campaign || '',
            utm_content: calcAttr().utm_content || '',
            utm_term: calcAttr().utm_term || '',
            client_user_agent: navigator.userAgent,
            client_ip_address: ''
          };

          fetch('https://n8n.empowerbuilding.ai/webhook/cost-calculator-webhook', {
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body: JSON.stringify(payload)
          }).catch(function(){}).finally(function(){
            // Show results regardless
            document.getElementById('calc-step-form').style.display   = 'none';
            document.getElementById('calc-step-results').style.display = 'block';
            document.getElementById('calc-results-thanks').textContent = '✅ Thank you, '+name+'! Here are your estimates:';
            document.getElementById('res-owner').textContent    = calcFmt(r.owner);
            document.getElementById('res-gc').textContent       = calcFmt(r.gc);
            document.getElementById('res-savings').textContent  = calcFmt(r.gc - r.owner);
            document.getElementById('res-savings-pct').textContent = Math.round((1-r.owner/r.gc)*100)+'% savings with owner-builder approach';

            var bd = document.getElementById('res-breakdown');
            bd.innerHTML = '';
            var rows = [
              ['Living Space ('+r.living+' SF)', calcFmt(r.living * r.f.living)],
              ['Bedrooms ('+r.beds+')', calcFmt(r.beds * r.f.bedroom)],
              ['Bathrooms ('+r.baths+')', calcFmt(r.baths * r.f.bathroom)]
            ];
            if(r.garage>0) rows.push(['Garage/Shop ('+r.garage+' SF)', calcFmt(r.garage * r.f.garage)]);
            if(r.storage>0) rows.push(['Storage ('+r.storage+' SF)', calcFmt(r.storage * r.f.garage)]);
            if(r.patio>0)  rows.push(['Patio ('+r.patio+' SF)', calcFmt(r.patio * r.f.patio)]);
            if(city && city.m!==1.0) rows.push(['Location ('+city.name+')', ((city.m-1)*100).toFixed(0)+'%']);
            rows.forEach(function(row){
              bd.innerHTML += '<div style="display:flex;justify-content:space-between;color:#ccc;padding:4px 0;border-bottom:1px solid #2a2a2a;">'
                +'<span>'+row[0]+'</span><span style="color:#fff;font-weight:600;">'+row[1]+'</span></div>';
            });
          });
        }
        
/* ===== smart sticky panel (12/2): panel taller than viewport -> pin its BOTTOM
   (buy buttons stay reachable) instead of top-pinning with the CTA cut off ===== */
(function(){
  var p = document.querySelector('aside.panel');
  if(!p) return;
  function upd(){
    if(window.innerWidth < 960){ p.style.top = ''; return; }
    var h = p.offsetHeight, vh = window.innerHeight;
    p.style.top = (h + 120 > vh) ? (vh - h - 24) + 'px' : '96px';
  }
  upd();
  window.addEventListener('resize', upd);
  window.addEventListener('load', upd);
  setTimeout(upd, 800);
})();
