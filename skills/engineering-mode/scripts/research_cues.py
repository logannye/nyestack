"""Suggest mathematical operations from nearby clues in the user's own question.

The labels are search phrases in the decision registry. The second field names
existing structures in the question map. Each alternative groups words by role.
Require distinct clues for all roles of one alternative. Negative questions can match too.
A trailing star matches a word stem. The result establishes no condition or duty.
"""

from collections import defaultdict
import re


OPERATIONS = (
    ("additive tree metric", "trees metric paths",
     ("tree* branch* phylogen*",
      "distance* length* metric*",
      "leaf leaves tip tips taxon taxa vertic* species node* internal*",
      "sum* pairwise* additiv* determin* recover* reconstruct* branch* neighbor* neighbour* unique*"),),
    ("averaging consensus", "linear limit stability",
     ("average* averaging mean mix* blend* smooth*",
      "neighbor* neighbour* network* link* connect* adjacent peer* graph*",
      "repeated* round* iterat* next agree* approach* converg* eventually update*"),
     ("swap* exchang* alternate* copi* copy",
      "connected* join* neighbor* neighbour* link*",
      "reading value* opinion estimate number load",
      "agree* approach* converg* common closer equal* sync*"),
     ("mix* weight* fraction* mean",
      "other* neighbor* neighbour* connect* network*",
      "agree* equal* identical* same consens*",
      "round step* repeat* iterat* converge* eventually"),),
    ("basis exchange", "counting exchange",
     ("basis bases independent* maximal* span* matroid*",
      "independent* extend* add* swap* exchang* replace* augment*",
      "size* count* cardinal* same* smaller* more larger* number* length*"),),
    ("capture avoiding substitution", "binding",
     ("term expression variable placeholder parameter function lambda",
      "substitut* replac* insert* inline inlining past* plug*",
      "bind* scope* captur* free name renam* type clash* shadow*"),
     ("free bound local",
      "variable name identifier",
      "clash* shadow* conflict* renam* captur* bind*"),
     ("function lambda scope* declaration*",
      "bound* free local outer",
      "renam* inline substitution* reference* replace* shadow*"),),
    ("central force", "flow invariant balance",
     ("force* accelerat* velocity* particle*",
      "radial* center* centre* central* origin* inward* attract*",
      "angular* momentum* area* torque* swept* conserve* preserv* constant* unchanged*"),),
    ("closed system balance", "linear balance",
     ("transfer* exchang* outflow inflow debit* receiv* redistribut* circulat*",
      "total amount sum net stock supply budget mass flow",
      "constant same unchanged preserv* cancel* chang* conserv* fixed remain*"),
     ("incoming outgoing enter* leave* between",
      "total amount sum net stock mass inventory",
      "balanc* transfer* movement* flow* cancel*"),
     ("weight* sum* total* count* observ* inventor*",
      "column* matrix* equation* reaction* stoichio* flux* process* rate*",
      "balanc* cancel* preserv* conserv* left* invariant* zero* null* unchanged* net"),
     ("enter* incoming* outgo* inflow* outflow* receiv* leave* source* remov* add* exchange*",
      "account* box bin compartment* stock* reserv* amount*",
      "conserv* chang* count* remain* total* overall* fixed* same* equal*"),),
    ("compact image", "metric topology",
     ("continu*",
      "compact bounded closed",
      "image map function"),
     ("closed* compact* bounded* converg* subsequence*",
      "map* project* send* applied* transform* function* valu* output* image* set* range* limit*",
      "continu* discontinu* jump* broken* limit* smooth*"),),
    ("complete positivity", "channels",
     ("quantum qubit density",
      "state channel operat* evol* rule",
      "partner entangl* joint larger ancilla* auxiliary correlat* untouched composit* environment"),
     ("entangl* subsystem* qubit* quantum",
      "partial* positiv* joint* entangled*",
      "ancilla* part operation* act map* transform* channel* bipartite*"),),
    ("conditional adjustment", "conditioning moments",
     ("treatment* intervention* causal* exposure*",
      "outcome* effect* response*",
      "confound* strata control* covariate* group* average*"),
     ("treat* expos* interven* outcome* response*",
      "group* strat* condition* baseline* risk* age control* adjust* compar* confound*",
      "differenc* averag* effect* contrast* weight* estimate* counterfact* random* compar*"),),
    ("contraction mapping", "stability",
     ("gap* distance* separation* closer* contract* apart*",
      "shrink* reduc* halv* decreas* increas* factor* contract* smaller* closer*",
      "fix resting* stable* unique* settl* converg* iterat* equilibrium* common* repeat* limit*"),),
    ("convex minimum", "variation optimality",
     ("convex* concave* bowl* curv*",
      "cost* optim* minimi* best* lower* less* cheapest* global*",
      "stationary* derivative* slope* gradient* local* nearby* zero* interior* chang*"),
     ("slope* derivative* gradient* flat* stationary*",
      "zero* vanish* interior* local* point*",
      "global* least* minimu* cheapest* optim* improv* value* cost*"),),
    ("coordinate change", "charts",
     ("chart coordinate map axis axes frame grid",
      "overlap* scale change* rotat* transform* reparametri* label* unit",
      "slope gradient* tangent* derivative* vector differential* direction* angle"),
     ("basis frame chart coordinate* grid",
      "different* transform* rotat* replac* conversion",
      "component* represent* covector* vector* direction*"),),
    ("counting by bijection", "counting",
     ("pair* match* assign* correspond* biject*",
      "count* size cardinal* total equal* many numerous",
      "collection set object element member item outcome configuration way"),
     ("two several multiple different many",
      "share* same repeat* duplicat* twice",
      "number size count* total equal*",
      "assign* pair* match* each every"),
     ("assign* link* match* pair* correspond* map*",
      "unique* twice repeated duplicate* revers* inverse missing unpaired",
      "element* object* outcome* count* collection* member* size cardinal*"),),
    ("cut elimination", "deduction recursion",
     ("deriv* proof sequent* formula",
      "intermediate lemma* cut auxiliary",
      "avoid* eliminat* remov* reduc* normal* without"),),
    ("distance geometry", "linear action metric",
     ("distance* metric*",
      "atom* point* molecule* shape* configuration*",
      "rigid* isometr* mirror* handed* rotat* orthogon* translat* reflect* congruen*",
      "pair* label* match* agree* equal* same* correspond*"),),
    ("dominated convergence", "limit integral",
     ("sequence* limit* converg* pointwise* almost* vanish* settle* tend*",
      "integr* area* curve* averag* expectation* mean* mass*",
      "bound* dominat* controll* bigger* finit* majorant* everywhere* spike* peak* narrow* single* common* below* under*"),
     ("function* sequence* signal* probabilit* value*",
      "fix point* each* any every* zero*",
      "tall* narrow* spike* thinner* mov peak* shift*",
      "area* integr* vanish* mass* converg* total* mean*"),),
    ("error propagation", "scale recursion error",
     ("step* grid* discret* mesh approximation",
      "derivative* slope* equation* euler*",
      "error* accuracy* precision* converg*"),
     ("step* discret* grid* tick* increment* mesh* euler* tangent*",
      "estimate* approximat* error* order* accurac* bound*",
      "finish* time* interval* horizon* global* constant* endpoint* final* total*",
      "small* slope* growth* grow* step* local* derivativ* width* size* constant* method* scheme*"),),
    ("field energy balance", "balance localization",
     ("magnetic* electromagnet* maxwell* electric*",
      "energy* work* charge* radiation*",
      "flux* boundary* outward* transport* source* conservation* balance* local* field*"),),
    ("first variation", "variation differentiation",
     ("path curve trajector* end boundary boundari*",
      "nudge* perturb* tweak* shift* deform* move* vary* variation*",
      "cost minimi* least* shortest* optimum* cheapest* vanish* stationary optimal*"),
     ("length energy path curve integral",
      "perturb* chang* variat* adjust* deform*",
      "endpoint* end boundar* fixed",
      "first* stationary* derivativ* minim* optim* vanishes"),
     ("action* integral* functional* cost* length* energy*",
      "path* curve* trajector* endpoint*",
      "stationary* minimize* vanishes* change* minimum* variation*",
      "end boundary* equation* differenti* fixed* free* mov"),),
    ("flow uniqueness", "flow metric",
     ("initial* start* trajectory* solution* curve* flow* equation*",
      "lipschitz* slope* velocity* vector* derivati* field*",
      "uniq* same* coincid* separate* apart* differ* fork* diverge* two*"),),
    ("greedy shortest paths", "paths optimality",
     ("distance cost price time weight fare",
      "road edge route arc travel* leg journey graph vertex node",
      "smallest cheapest least nearest shortest lowest minimum closest",
      "select* pick* fix updat* mark* greed* choos* final* settl* negative"),
     ("distance* cost* weight* fare*",
      "graph* route* edge* path* road*",
      "closest shortest cheapest smallest least minimum",
      "never cannot improv* reduc* cheaper* reconsid* negative*"),
     ("path* route* road* arc edge* node* graph* vertex* destination*",
      "shortest* minimum* quick* nearest* cheap*",
      "negative* nonnegative* cost* length* weight* distance* final* settl* greedy* unexplored*"),),
    ("heat and work balance", "balance thermodynamics",
     ("work* energy",
      "heat thermal",
      "gain* lost change* balance* sign* convert*"),
     ("temperatur* hot cold* bath* heat* thermal*",
      "heat* efficiency* work* ratio* extract* energy* convert*",
      "engin* cycle* cycli* reversib* bound* ceiling* fixed* reservoir* second* return*"),),
    ("inductive safety invariant", "invariant paths",
     ("state configuration transition update",
      "reach* forbid* invalid unsafe avoid* impossible never",
      "initial start* step* allow* legal"),
     ("invariant* safe* forbidden* unreach* bad harmful*",
      "state* initial* allowed* transition* step* update* instruction* variable* starting*",
      "preserv* exclud* bound* every* reach* prove* holds* induct* possible* remain*"),),
    ("integer partitions", "arithmetic counting",
     ("partition* part* summand* sum* decompos*",
      "odd even twice distinct* repeat* powers*",
      "number integer* count* way positive different* unique*"),),
    ("interchange of sums", "limit integral",
     ("column horizontal down rectangular",
      "row vertical double across",
      "sum* add* series total*",
      "infinite endless forever converg* absolut* finite swap* order*"),
     ("series infinite summable convergence converges",
      "rearrang* interchang* reorder* swap* double",
      "sum* limit* add* order*"),
     ("limit* convergence converging pointwise",
      "swap* exchang* interchang* pass* bring* inside",
      "integral* integration expectation* summation* average*"),),
    ("interval analysis", "order simulation",
     ("integer* counter* variable* program* assignment* loop* abstract*",
      "interval* bound* range* concret*",
      "reach* cover* enclos* miss* sound* overapprox* possible* state* all"),),
    ("invariant region", "flow stability invariant",
     ("state* map* iterat* trajector* controller* update* feedback* dynamic*",
      "box* polytope* polyhed* region* rectangular*",
      "corner* vertic* vertex* convex* affine*",
      "remain* stay* return* back safe* insid* contain* map* preserv* keep*"),),
    ("least fixed point", "order invariant",
     ("monoton* enlarg* increas* grow*",
      "input* output* approxim*",
      "iterat* finite* step* round*",
      "least* smallest* stable* fixed*"),
     ("order* inclusion* subset lattice monotone increasing",
      "operator function mapping update map",
      "least smallest minimal",
      "fixed stationary unchanged"),
     ("add* enlarg* generat* accumu* iterat* repeat* kept keep start* seed*",
      "rule* closure prerequisit* requir* dependenc* consequence*",
      "small* minimal* unchanged fixed* further reach* stable"),
     ("rule* eligib* dependenc* requisit* enabled infer*",
      "appl* add* initial* start* first order",
      "negative* missing absent* remov* delet* unless forbidden*",
      "result* same unique* final conflu* order"),
     ("intersect* meet* upper lower lattice* inclu* contain* subset*",
      "monoton* order* increas* preserv* subset*",
      "fix stable* invariant* stationary* least* greatest*"),),
    ("linear quotient", "quotient linear",
     ("vector linear subspace kernel",
      "class quotient coset modulo discard* equivalent* identified",
      "map* rule* operator* representative* express* answer* image* identify*"),
     ("linear vector",
      "represent* stand equivalent* differ*",
      "choice same identical independent unique*"),
     ("coset modulo quotient* representative*",
      "map* arrow rule image valu*",
      "chosen* choos* well independence independent same free"),),
    ("local continuity equation", "integral balance localization",
     ("mass* fluid* volume* flow* mov motion* region* parcel* material* density*",
      "total* every* each* amount* conserv* same* accumulat* integr*",
      "local* point* transport* field* velocity* divergence* equation* density*"),),
    ("logistic growth", "limit flow stability",
     ("rate* growth* grow* population* abundance*",
      "capacity* limit* ceiling* level* threshold* logistic* carrying*",
      "positive* start* zero* approach* converg* empty* recover* decrease* exceed* above* below* settle* stable*"),),
    ("metric connection", "charts topology",
     ("torsion* covariant* parallel* connection* differentiati* derivativ* transport* geodesic*",
      "metric* length* angle* inner* riemann*",
      "preserv* compatib* symmetr* torsion* unique* only* determine*"),),
    ("no cloning", "channels",
     ("copi* copy* clon* duplicat* replicat*",
      "quantum* qubit* orthogonal* nonorthogonal* overlap*",
      "pair* both* state* pure* device* register* perfectly* unknown*"),),
    ("observable trace preservation", "histories simulation",
     ("compil* instruction* code*",
      "program* source* implement*",
      "trace* sequence* event* observ* read*",
      "match* same* preserv* equivalen* agree* order*"),
     ("compil* transpile* translat* optimiz*",
      "program machine instruction source implementation",
      "output sequence event trace intermediate",
      "same preserv* agree* equivalen* match* identical"),
     ("program* compil* rewrite* implementation* optimiz*",
      "output* input* behavior* behaviour* print* emit* log* message* event* observ*",
      "order* revers* swap* same* trace* sequence* final* identic* visible* different*",
      "same* differ* match* preserv* equivalent* final* result* value* behavior* behaviour*"),),
    ("orbit counting", "quotient action counting",
     ("cyclic* circular* rotat* permut* action* necklace* reflect*",
      "averag* count* number size length divid* total distinct* many",
      "fixed* preserv* label* color* colour* remain* repeat* identic* equivalen* same* pattern* position* stabiliz* orbit*"),
     ("group* stabiliz* orbit*",
      "count* quotient* number how many divid* size*",
      "same* invari* fix distinct* different* repeated* free* equivalent* arrang* class*"),),
    ("oscillator spectrum", "spectrum differentiation channels",
     ("hermite* oscillator* gaussian*",
      "eigen* energy* hamiltonian* level*",
      "equation* polynomial* differentiat* derivativ* harmonic* solut* state*"),),
    ("phase locking", "flow threshold",
     ("phase* oscillator* rhythm* pendulum* clock* beat*",
      "frequenc* speed* coupl* strength* differ*",
      "lock* synchron* constant* fixed* threshold* align* settle*"),),
    ("primal dual bounds", "optimality",
     ("price* dual* constraint* multiplier* feasible*",
      "feasible* plan* solution* cost* primal* inequalit*",
      "equal* match* same* identic* gap* lower* valid*",
      "certif* cheap* minimi* optim* best* improv* prove* rule*"),),
    ("product probability", "products",
     ("chance* probabilit* odds proportion* likelihood*",
      "draw* toss* flip* pick* event* trial* sample* repeat* roll* outcome*",
      "twice both pair* joint together multiply product* second independently replacement"),
     ("independent* marginal* dependent* conditional* joint*",
      "multiply* product* same equal chance*",
      "event* draw* outcome* probabilit* distribution*"),
     ("allele* gene* genotyp* variant* matern* parent*",
      "frequency* frequencies* chance* probabilit* count* proportion* homozyg* heterozyg*",
      "pair* two* copies* draw* random* independen* match* inherited* sampl* combi*"),),
    ("propositional soundness", "deduction",
     ("truth true false validity valid valuation*",
      "infer* rule* step move premis* prov* derive* derivation* deduct* argument*",
      "statement* line* assignment* truth true conclusion* formula assum* every"),
     ("proof* derivation* premise* rule* inference*",
      "evaluat* truth true valuat* satisf* boolean*",
      "all every always guarantee* valid* sound* preserv* possible"),),
    ("rate optimization", "variation optimality",
     ("rate* reward* yield* gain* return* intake*",
      "cycle* duration* travel* journey* time*",
      "maximi* best* optim* marginal*",
      "patch* visit* reset* forag* residence* overhead*"),),
    ("quadratic stability", "flow linear stability",
     ("quadratic* matrix* energy* norm* lyapunov*",
      "decreas* decay* shrink* negative* strict* derivative* definite*",
      "stab* approach* equilibrium* converge* zero* linear* trajectory* rate* asymptot*"),),
    ("rank nullity", "linear homomorphism",
     ("input* domain* dimensi* variable* parameter* column*",
      "output* range image* reading* measurement* row constraint* rank*",
      "linear independent* degrees* vector* redundan*",
      "zero kernel null* silenc* unchang* chang* invisible* free count* ways dimension* detect* many"),
     ("linear matrix transformation* map*",
      "independent* basis* dimension* rank*",
      "kernel null* zero image* range* freedom*"),),
    ("roundoff accumulation", "recursion error",
     ("round* truncat* decimal floating* precision digit",
      "add* sum* accumulat* arithmeti* comput* subtract* bracket parenthes*",
      "exact* error difference bound* drift* stray* order accuracy differ*"),
     ("binary decimal* floating* precision* mantissa*",
      "bracket* parenthes* order* reord* associative*",
      "total* sum* add* subtract* result*"),
     ("approx* precis* truncat* decimal* round* digit*",
      "total* sum* add* accumulat* result*",
      "away* exact* order* lose* cancel* correct* worse* clos* differ* reliable*"),),
    ("self adjoint spectrum", "linear spectrum",
     ("eigenvalue* spectr*",
      "operator* matrix",
      "hermitian adjoint unbounded"),
     ("matrix* operator* eigen* transformation*",
      "adjoint* hermitian* symmetric* transpose* conjugat*",
      "real* spectrum* eigen* imaginar* scalar* complex*"),
     ("eigenvalue* spectrum spectral* eigenvector*",
      "real* imaginar* complex*",
      "operator* matrix* space* momentum* action* symmetric* domain*"),),
    ("spanning tree exchange", "trees exchange",
     ("graph* network* node* town* vertex* vertic*",
      "component* cycle* forest*",
      "link* bridge* connect* edge* road* join*",
      "minim* weight* cost* cheap* lightest* price*"),
     ("edge* link* graph* wire* cable* connect*",
      "cheapest* least* lightest* cheap* minimum* weight* increas* sort*",
      "tree* connect* cycle* loop* spanning* component*",
      "skip* accept* first* pick* replac* choos* cycle* loop* greedy* total* optimal* minimu*"),),
    ("stationary distribution", "kernel stability",
     ("markov transition probability probabilities random",
      "distribution fraction frequency proportion",
      "stationar* unchanged invariant equilibrium long* limit*"),
     ("probabilit* transition* odd* chain* hop* chance* distribut* random*",
      "unchang* invariant* steady* stationary* settl* equilibrium* remain* mix* limit* start*",
      "period* alternat* unique* spread* converg* reach* remain* move* starting* exactly* constant* distribution* repeat*"),
     ("markov* chain* transition* stochastic* probabilit*",
      "return* reach* connected* irreducib* positive* cycle* time* recurrent*",
      "unique* fixed* invariant* long* distribut* frequency* averag* fraction* mix*"),),
    ("subgroup order", "quotient action counting",
     ("group subgroup* element*",
      "divid* multiple* order* equal* size* partition*",
      "subgroup* coset* parent* finite cardinal* index"),),
    ("subset construction", "language simulation",
     ("machine automaton automata recognizer",
      "possible nondetermin* branch* subset set",
      "input* word* string symbol* accept*",
      "deterministic* single* equivalent* same"),
     ("machine* automa* word* letter* symbol* accept*",
      "run* path* state* branch* possibilit*",
      "set* many* merging* merge* number* count* same*",
      "state* path* accept* multiplic* determin* count* run*"),),
    ("symbolic differentiation", "recursion differentiation",
     ("differentiat* derivative",
      "symbol* expression* polynomial* syntax* formula",
      "algorithm rule* computed compute* simplif* recurse* program*"),
     ("derivative* differentiat* slope*",
      "symbol* expression* polynomial* syntax* formula* division* quotient*",
      "routine* program* valid* procedure* compute* evaluate* rules* simplif* evaluat* verif* correct* divisor* always*"),),
    ("trace preservation", "invariant channels",
     ("density* quantum* operator* matrix*",
      "trace* diagonal* probabilit* weight* normaliz* normalis*",
      "dissipat* jump* evol* open* generator* invariant* conserv* preserv* noise* constant* time* remain*"),),
    ("tree edge count", "counting trees",
     ("vertex vertic* node* point* graph* tree* path* connect* cluster* network*",
      "edge* link* connection* road* line* bridge* crossing*",
      "count* fewer many number less total minus single*",
      "tree* disconn* separate* forest* cycle* acyclic* loop* only connected* connect* fewer"),
     ("link* connect* between path* retrac*",
      "loop* circuit* acyclic* cycle* path*",
      "edge* bridge* route* vertex* vertice* node* graph* road*",
      "count* many number exactly fewer possible* total"),),
    ("type preservation", "binding simulation",
     ("type* welltyped",
      "step* reduc* evaluat* substitut* run*",
      "preserv* remain* stay* still same chang* retain* type*"),),
    ("uniform continuity", "metric topology limit",
     ("interval* compact* closed* bounded*",
      "continuous* continuit* input* small* perturb* distance*",
      "uniform* common single* same* global* every* tolerance*",
      "point* output* location* depend* chang* close* choice* bound* delta*"),),
    ("union bound", "products risk",
     ("event* risk* chance* probabilit*",
      "union combined any either overlap*",
      "sum* add* exceed* bound* upper"),
     ("chance* probabilit* event fail* risk*",
      "either any least union* some overlap* together*",
      "sum* add* bound* upper* most* exceed* exact* independent* ceiling* maximum* likely*"),),
    ("unitary evolution", "spectrum invariant channels",
     ("quantum* hamiltonian* hermitian* wavefunction* schrodinger*",
      "norm* length* probabilit* unitary* amplitude*",
      "evol* time* preserv* chang* invariant* constant* stay* remain*"),),
    ("universal property", "homomorphism universal",
     ("object* function* arrow* map* pair* product* component* diagram* projection*",
      "every any arbitrary each all given",
      "uniqu* single* exactly* reversible* inverse* respect* factor* compos*",
      "correspond* projection* pair* morphism* object* map* arrow* match* readout* device* isomorph* adapter* output* coordinat*"),),
    ("winding number", "topology winding",
     ("chiral* gap* band*",
      "wind* loop* turn*",
      "change* deform* continu*",
      "origin* phase* gap* symmetr* topolog*"),
     ("loop* circl* curve* path* wind* wrap* round*",
      "hole* punctur* annulus disk* disc center centre point* plane* sphere* circle*",
      "shrink* wrap* slid* deform* unwind* wind* contract* continu* collaps* count* around* fill*"),
     ("loop* circle* closed",
      "around* winding* turn* wrap* deformation* integer*",
      "equivalent* deform* shrink* contract* topolog* homotop* class* point*"),),
)
PATTERNS = tuple((name, tags, *groups) for name, tags, *variants in OPERATIONS for groups in variants)


def vocabulary():
    exact, prefixes = defaultdict(list), defaultdict(list)
    for index, (_, _, *groups) in enumerate(PATTERNS):
        for group, alternatives in enumerate(groups):
            for term in alternatives.split():
                if term.endswith("*"):
                    prefixes[term[:-1]].append((index, group))
                else:
                    exact[term].append((index, group))
    return exact, prefixes


WORDS, STEMS = vocabulary()
LENGTHS = sorted({len(term) for term in STEMS})


def evidence(choices, start):
    """Match one distinct word per role. Overlapping roles can share candidates."""
    assigned = {}

    def place(role, tried):
        for word, pos in reversed(list(choices[role].items())):
            if pos < start or word in tried:
                continue
            tried.add(word)
            if word not in assigned or place(assigned[word], tried):
                assigned[word] = role
                return True
        return False

    if all(place(role, set()) for role in range(len(choices))):
        return sorted(assigned, key=assigned.get)
    return []


def interpretations(query):
    """Never use auxiliary file evidence as a clue, or combine distant contexts."""
    latest = defaultdict(lambda: defaultdict(dict))
    matches = {}
    for pos, token in enumerate(re.finditer("[a-z]+", query.casefold())):
        word = token.group()
        hits = set(WORDS.get(word, ()))
        if len(word) > 5 and word.endswith("ies"):
            hits.update(WORDS.get(word[:-3] + "y", ()))
        elif len(word) > 3 and word.endswith("s") and not word.endswith(("is", "ss", "us")):
            hits.update(WORDS.get(word[:-1], ()))
        for n in LENGTHS:
            if n <= len(word):
                hits.update(STEMS.get(word[:n], ()))
        for index, group in sorted(hits):
            phrase, structures, *groups = PATTERNS[index]
            if phrase in matches:
                continue
            seen = latest[index]
            words = seen[group]
            if len(words) >= 48:
                seen[group] = words = {w: t for w, t in words.items() if pos - t < 48}
            words[word] = pos
            if len(seen) == len(groups):
                clues = evidence(seen, pos - 47)
                if clues:
                    matches[phrase] = dict(structures=structures.split(), clues=clues)
    return matches


def subject_terms(rows, tokenize):
    """Index the question text and aliases, excluding proposed answers and obligations."""
    index = defaultdict(set)
    guides = {}
    for label, row in rows.items():
        text = " ".join([row["subject"], row["question"], *row["aliases"]])
        for word in tokenize(text):
            index[word].add(label)
        guides[label] = row["guide"], row["fit"]
    return dict(index), guides


def subject_hint(subjects, words):
    """Offer one specialist when several uncommon terms identify a distinct question."""
    index, guides = subjects
    scores = defaultdict(int)
    clues = defaultdict(list)
    for word in sorted(set(words)):
        examples = index.get(word, ())
        for label in examples:
            scores[label] += 1 + 20 // len(examples)
            if len(examples) <= 8:
                clues[label].append(word)
    top = sorted((k for k in scores if len(clues[k]) >= 2), key=scores.get, reverse=True)
    if not top:
        return None
    leader = top[0]
    if len(clues[leader]) < 3 or (len(top) > 1 and scores[leader] < scores[top[1]] + 8):
        return None
    guide, fit = guides[leader]
    if fit in ("specific", "adjacent"):
        return guide, f"possible {leader} ({fit} guide for {', '.join(clues[leader][:6])})"
    return None
