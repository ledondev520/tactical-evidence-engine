import json
import subprocess
import unittest
from pathlib import Path


def run_js(body):
    harness = r"""
const fs = require('fs'), vm = require('vm');
const elements = {};
function element(id) {
  return elements[id] ||= {
    id, value: '', disabled: false, hidden: false, textContent: '',
    clicks: 0, click() { this.clicks++; }, focus() { this.focused = true; },
    select() { this.selected = true; }, setAttribute() {},
    classList: {toggle() {}}, children: [], style: {}
  };
}
const document = {
  getElementById: element,
  querySelectorAll: () => [],
  querySelector: selector => selector === '.columns' ? element('columns') : selector === 'main' ? element('main') :
    selector === 'dialog[open]' ? (element('dialog').open ? element('dialog') : null) : null
};
const navigator = {clipboard: {writeText: async text => { globalThis.copied = text; }}};
const context = {document, navigator, console, Map, setTimeout};
vm.createContext(context);
const source = fs.readFileSync('web/app.js', 'utf8').split('\ninit().catch')[0];
const setup = `
function row(team, side, buy, n, observed, op, hits, casts, starts, missing=0) {
  return {team, map:'lotus', side, buy, n, observed, op, missing:{smoke:missing},
    agents:{}, starts:starts ? {'65':starts} : {}, sources:{},
    heat:{smoke:hits ? [[65,hits,casts,{}]] : []}};
}
data={home:'h', teams:{a:'Rivals',h:'Cloud9'}, briefs:[], rows:[
  row('a','attacker','full',10,8,3,4,7,2,2),
  row('a','defender','eco',5,4,1,2,3,1,1),
  row('a','defender','full',6,5,2,1,1,1),
  row('h','attacker','full',10,10,1,1,2,1),
  row('h','defender','eco',5,5,0,0,0,0),
  row('h','defender','full',6,4,1,2,2,1)
]};
$('team').value='a'; $('map').value='lotus'; $('side').value='all'; $('buy').value='all';
family='smoke'; layer='utility'; pin=65; active=profile('a'); peer=profile('h');
`;
vm.runInContext(source + '\n' + setup + '\n' + process.argv[1], context);
"""
    result = subprocess.run(
        ["node", "-e", harness, body], capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1]
    )
    if result.returncode:
        raise AssertionError(result.stderr)
    return result.stdout.strip()


class CoachWorkflowTests(unittest.TestCase):
    def test_utility_brief_distinguishes_casts_rounds_sides_and_holds(self):
        text = run_js("console.log(buildCoachBrief())")
        for expected in ["F7", "Lotus", "Rivals", "Cloud9", "11 casts", "7 / 21",
                         "Wilson 95% 17.2–54.6%", "Attack", "4 / 10", "Defense", "3 / 11",
                         "5 / 13", "VOD", "3 unmapped"]:
            self.assertIn(expected, text)

    def test_self_perspective_reverses_comparison(self):
        text = run_js("selfMode=true; active=profile('h'); peer=profile('a'); console.log(buildCoachBrief())")
        self.assertIn("Cloud9", text.splitlines()[0])
        self.assertIn("4 casts", text)
        self.assertIn("3 / 21", text)
        self.assertIn("Rivals", text)

    def test_holds_use_selected_side_but_full_buy_independent_of_economy(self):
        text = run_js("$('side').value='defender'; $('buy').value='eco'; active=profile('a'); peer=profile('h'); console.log(buildCoachBrief())")
        self.assertIn("2 / 5", text)
        self.assertIn("2 / 5", text.split("full-buy")[1])
        self.assertIn("Attack", text)
        self.assertIn("Defense", text)

    def test_operator_layer_uses_complete_snapshots_and_not_casts(self):
        text = run_js("layer='operator'; active=profile('a'); peer=profile('h'); console.log(buildCoachBrief())")
        self.assertIn("Operator", text)
        self.assertIn("4 / 17", text)
        self.assertIn("not applicable", text)
        self.assertNotIn("11 casts", text)

    def test_zero_rounds_and_unmapped_are_explicit(self):
        text = run_js("$('buy').value='light'; active=profile('a'); peer=profile('h'); console.log(buildCoachBrief())")
        self.assertIn("0 / 0", text)
        self.assertIn("unavailable", text)
        self.assertNotIn("NaN", text)

    def test_shortcut_guards_and_dispatch(self):
        result = json.loads(run_js(r"""
const key=(key, extra={})=>handleShortcut({key, target:{closest:()=>false}, preventDefault(){this.prevented=true}, ...extra});
let calls=[]; openBrief=b=>calls.push(b); data.briefs=[{id:1},{id:2}];
key('2'); key('1',{repeat:true}); key('1',{ctrlKey:true});
key('1',{target:{closest:()=>true}}); $('dialog').open=true; key('1'); $('dialog').open=false;
key('r'); key('s'); key('c'); key('?');
console.log(JSON.stringify({calls, reset:$('reset').clicks, self:$('self').clicks, copy:$('copyBrief').clicks, help:$('help').clicks}));
"""))
        self.assertEqual(result, {"calls": [{"id": 2}], "reset": 1, "self": 1, "copy": 1, "help": 1})

    def test_clipboard_rejection_offers_selected_manual_copy(self):
        result = json.loads(run_js(r"""
navigator.clipboard.writeText=async()=>{throw Error('denied')};
copyCoachBrief().then(()=>console.log(JSON.stringify({hidden:$('copyFallback').hidden,
  selected:$('copyFallback').selected, value:$('copyFallback').value, feedback:$('copyFeedback').textContent})));
"""))
        self.assertFalse(result["hidden"])
        self.assertTrue(result["selected"])
        self.assertIn("F7", result["value"])
        self.assertIn("copy", result["feedback"].lower())

    def test_clipboard_success_and_disabled_copy(self):
        result = json.loads(run_js(r"""
let writes=0, text=''; navigator.clipboard.writeText=async value=>{writes++; text=value};
$('copyBrief').disabled=true;
copyCoachBrief().then(async()=>{$('copyBrief').disabled=false; await copyCoachBrief();
  console.log(JSON.stringify({writes,text,feedback:$('copyFeedback').textContent}));});
"""))
        self.assertEqual(result["writes"], 1)
        self.assertIn("F7", result["text"])
        self.assertIn("copied", result["feedback"].lower())

    def test_stale_copy_completion_does_not_restore_old_fallback(self):
        result = json.loads(run_js(r"""
let reject; navigator.clipboard.writeText=()=>new Promise((resolve,r)=>{reject=r});
const pending=copyCoachBrief(); invalidateCoachBrief(); reject(Error('denied'));
pending.then(()=>console.log(JSON.stringify({hidden:$('copyFallback').hidden, feedback:$('copyFeedback').textContent})));
"""))
        self.assertEqual(result, {"hidden": True, "feedback": ""})

    def test_selected_cell_survives_empty_side(self):
        result = json.loads(run_js(r"""
for(let i=0;i<100;i++) cellButtons.push($('cell'+i));
paint=()=>{}; $('buy').value='light'; active=profile('a'); peer=profile('h');
renderMap(65);
console.log(JSON.stringify({pin, disabled:cellButtons[65].disabled, copy:$('copyBrief').disabled}));
"""))
        self.assertEqual(result, {"pin": 65, "disabled": False, "copy": False})

    def test_refresh_ignores_out_of_order_shards(self):
        result = json.loads(run_js(r"""
data.sha256='synthetic'; let pending={}, renders=0;
shard=(team,map)=>new Promise(resolve=>{pending[team+map]=resolve});
render=()=>{renders++};
const first=refresh(); $('map').value='pearl'; const second=refresh();
pending['apearl']([{id:'new'}]); pending['hpearl']([]);
second.then(()=>{pending['alotus']([{id:'old'}]); pending['hlotus']([]); return first;})
  .then(()=>console.log(JSON.stringify({rows:data.rows,renders})));
"""))
        self.assertEqual(result, {"rows": [{"id": "new"}], "renders": 1})


    def test_zero_hits_do_not_assume_a_cast(self):
        text = run_js("pin=66; console.log(buildCoachBrief())")
        self.assertIn("No mapped hits in G7", text)
        self.assertIn("0 / 21", text)
        self.assertNotIn("precede a rotation", text)

    def test_specific_vod_question_tracks_family_and_cell(self):
        text = run_js("console.log(buildCoachBrief())")
        self.assertIn("first smoke from F7", text)
        self.assertIn("rotation", text)
        self.assertIn("**VOD question**", text)
        self.assertIn("5 / 13 (38.5%)", text)


if __name__ == "__main__":
    unittest.main()
