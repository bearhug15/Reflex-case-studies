(set-option :produce-models true)
(set-logic ALL)
; ReflexBase.thy in SMT-LIB 2.6: the semantics verification conditions are stated against.
;
; A transcription, not a model of its own. Every datatype and function below is the one of
; the same name in ReflexBase.thy, and agrees with it on every value Isabelle can build -
; so any Isabelle model of a condition is also a model here, and an unsat answer is a proof
; of the Isabelle condition. Where SMT cannot say exactly what Isabelle says, it says less,
; never more:
;   - nat is Int. Isabelle's nats are the non-negative ones, on which the operations agree;
;     subtraction is truncated, as it is on nat.
;   - A struct or an array is a value of the uninterpreted sort Agg, read and written
;     through aget/aset - cvc5 cannot nest an array inside the datatype it belongs to.
;     Isabelle's functions are one interpretation of it.
;   - Names - of variables, processes and states - are strings, as they are in Isabelle.

(declare-sort Agg 0)

(declare-datatypes ((Access 0) (Path 0)) (
  ((AccessField (fieldOf String)) (AccessIndex (indexOf Int)))
  ((pnil) (pcons (phead Access) (ptail Path)))))

(declare-datatypes ((Val 0)) (
  ((ValBool (vBool Bool)) (ValInt (vInt Int)) (ValNat (vNat Int)) (ValReal (vReal Real))
   (ValStruct (vStruct Agg)) (ValArray (vArray Agg)) (Nil))))

(declare-datatypes ((State 0)) (
  ((emptyState)
   (setVar (setVarPrev State) (setVarName String) (setVarValue Val))
   (toEnv (toEnvPrev State))
   (setPstate (setPstatePrev State) (setPstateProcess String) (setPstateState String))
   (reset (resetPrev State) (resetProcess String)))))

; ------------------------------------------------------------------ aggregates

(declare-fun aget (Agg Access) Val)
(declare-fun aset (Agg Access Val) Agg)
; \<lambda>_. Nil, what defaultVal gives a struct or an array.
(declare-const aNil Agg)
(assert (forall ((k Access)) (! (= (aget aNil k) Nil) :pattern ((aget aNil k)))))
(assert (forall ((a Agg) (k Access) (v Val))
  (! (= (aget (aset a k v) k) v) :pattern ((aset a k v)))))
(assert (forall ((a Agg) (k Access) (j Access) (v Val))
  (! (=> (not (= k j)) (= (aget (aset a k v) j) (aget a j))) :pattern ((aget (aset a k v) j)))))

; ------------------------------------------------------------------ arithmetic as in HOL

(define-fun isaNat ((i Int)) Int (ite (< i 0) 0 i))
; Subtraction on nat stops at zero.
(define-fun natMinus ((a Int) (b Int)) Int (ite (>= a b) (- a b) 0))
; HOL's div rounds towards minus infinity and divides by zero to zero; SMT-LIB's is
; Euclidean and leaves zero unspecified. They agree for a positive divisor.
(define-fun isaDiv ((a Int) (b Int)) Int
  (ite (= b 0) 0 (ite (> b 0) (div a b) (div (- a) (- b)))))
(define-fun isaMod ((a Int) (b Int)) Int (- a (* b (isaDiv a b))))
(define-fun isaRealDiv ((a Real) (b Real)) Real (ite (= b 0.0) 0.0 (/ a b)))
; Bit operations and shifts are left uninterpreted: what follows from them is not used,
; which costs proofs but never soundness.
(declare-fun bitAnd (Int Int) Int)
(declare-fun bitOr (Int Int) Int)
(declare-fun bitXor (Int Int) Int)
(declare-fun shiftLeft (Int Int) Int)
(declare-fun shiftRight (Int Int) Int)

; ------------------------------------------------------------------ values

(define-fun theBool ((v Val)) Bool
  (match v (((ValBool b) b) ((ValInt i) (not (= i 0))) ((ValNat n) (not (= n 0))) (other false))))
(define-fun theInt ((v Val)) Int
  (match v (((ValInt i) i) ((ValNat n) n) ((ValBool b) (ite b 1 0)) (other 0))))
(define-fun theNat ((v Val)) Int
  (match v (((ValNat n) n) ((ValInt i) (isaNat i)) ((ValBool b) (ite b 1 0)) (other 0))))
(define-fun theReal ((v Val)) Real
  (match v (((ValReal r) r) ((ValInt i) (to_real i)) ((ValNat n) (to_real n)) (other 0.0))))

(define-fun defaultVal ((v Val)) Val
  (match v (((ValBool b) (ValBool false)) ((ValInt i) (ValInt 0)) ((ValNat n) (ValNat 0))
            ((ValReal r) (ValReal 0.0)) ((ValStruct a) (ValStruct aNil))
            ((ValArray a) (ValArray aNil)) (Nil Nil))))

; Recursive functions are given by their defining equations, one per constructor, each
; triggered only where the function meets that constructor - exactly the equations of the
; primrec in ReflexBase.thy. A function applied to a state whose shape is not known is not
; unfolded at all: define-fun-rec would unfold it on and on, before the solver learnt which
; state it is.

(declare-fun applyAccess (Val Path) Val)
(assert (forall ((v Val)) (! (= (applyAccess v pnil) v) :pattern ((applyAccess v pnil)))))
(assert (forall ((v Val) (k Access) (rest Path))
  (! (= (applyAccess v (pcons k rest))
        (ite (and ((_ is AccessField) k) ((_ is ValStruct) v)) (applyAccess (aget (vStruct v) k) rest)
        (ite (and ((_ is AccessIndex) k) ((_ is ValArray) v)) (applyAccess (aget (vArray v) k) rest)
             (defaultVal v))))
     :pattern ((applyAccess v (pcons k rest))))))

(declare-fun updValPath (Val Path Val) Val)
(assert (forall ((v Val) (w Val)) (! (= (updValPath v pnil w) w) :pattern ((updValPath v pnil w)))))
(assert (forall ((v Val) (k Access) (rest Path) (w Val))
  (! (= (updValPath v (pcons k rest) w)
        (ite (and ((_ is AccessField) k) ((_ is ValStruct) v))
             (ValStruct (aset (vStruct v) k (updValPath (aget (vStruct v) k) rest w)))
        (ite (and ((_ is AccessIndex) k) ((_ is ValArray) v))
             (ValArray (aset (vArray v) k (updValPath (aget (vArray v) k) rest w)))
             w)))
     :pattern ((updValPath v (pcons k rest) w)))))

; ------------------------------------------------------------------ states

(declare-fun getVarVal (State String Path) Val)
(assert (forall ((x String) (p Path)) (! (= (getVarVal emptyState x p) Nil) :pattern ((getVarVal emptyState x p)))))
(assert (forall ((s State) (v String) (w Val) (x String) (p Path))
  (! (= (getVarVal (setVar s v w) x p) (ite (= v x) (applyAccess w p) (getVarVal s x p)))
     :pattern ((getVarVal (setVar s v w) x p)))))
(assert (forall ((s State) (x String) (p Path))
  (! (= (getVarVal (toEnv s) x p) (getVarVal s x p)) :pattern ((getVarVal (toEnv s) x p)))))
(assert (forall ((s State) (q String) (r String) (x String) (p Path))
  (! (= (getVarVal (setPstate s q r) x p) (getVarVal s x p)) :pattern ((getVarVal (setPstate s q r) x p)))))
(assert (forall ((s State) (q String) (x String) (p Path))
  (! (= (getVarVal (reset s q) x p) (getVarVal s x p)) :pattern ((getVarVal (reset s q) x p)))))

(define-fun setVarVal ((s State) (v String) (p Path) (w Val)) State
  (setVar s v (updValPath (getVarVal s v pnil) p w)))

(declare-fun getPstate (State String) String)
(assert (forall ((p String)) (! (= (getPstate emptyState p) "stop") :pattern ((getPstate emptyState p)))))
(assert (forall ((s State) (v String) (w Val) (p String))
  (! (= (getPstate (setVar s v w) p) (getPstate s p)) :pattern ((getPstate (setVar s v w) p)))))
(assert (forall ((s State) (p String))
  (! (= (getPstate (toEnv s) p) (getPstate s p)) :pattern ((getPstate (toEnv s) p)))))
(assert (forall ((s State) (q String) (r String) (p String))
  (! (= (getPstate (setPstate s q r) p) (ite (= p q) r (getPstate s p))) :pattern ((getPstate (setPstate s q r) p)))))
(assert (forall ((s State) (q String) (p String))
  (! (= (getPstate (reset s q) p) (getPstate s p)) :pattern ((getPstate (reset s q) p)))))

(declare-fun substate (State State) Bool)
(assert (forall ((a State)) (! (= (substate a emptyState) (= a emptyState)) :pattern ((substate a emptyState)))))
(assert (forall ((a State) (s State) (v String) (w Val))
  (! (= (substate a (setVar s v w)) (or (= a (setVar s v w)) (substate a s))) :pattern ((substate a (setVar s v w))))))
(assert (forall ((a State) (s State))
  (! (= (substate a (toEnv s)) (or (= a (toEnv s)) (substate a s))) :pattern ((substate a (toEnv s))))))
(assert (forall ((a State) (s State) (q String) (r String))
  (! (= (substate a (setPstate s q r)) (or (= a (setPstate s q r)) (substate a s))) :pattern ((substate a (setPstate s q r))))))
(assert (forall ((a State) (s State) (q String))
  (! (= (substate a (reset s q)) (or (= a (reset s q)) (substate a s))) :pattern ((substate a (reset s q))))))

(declare-fun toEnvNum (State State) Int)
(assert (forall ((a State)) (! (= (toEnvNum a emptyState) 0) :pattern ((toEnvNum a emptyState)))))
(assert (forall ((a State) (s State) (v String) (w Val))
  (! (= (toEnvNum a (setVar s v w)) (ite (= a (setVar s v w)) 0 (toEnvNum a s))) :pattern ((toEnvNum a (setVar s v w))))))
(assert (forall ((a State) (s State))
  (! (= (toEnvNum a (toEnv s)) (ite (= a (toEnv s)) 0 (+ (toEnvNum a s) 1))) :pattern ((toEnvNum a (toEnv s))))))
(assert (forall ((a State) (s State) (q String) (r String))
  (! (= (toEnvNum a (setPstate s q r)) (ite (= a (setPstate s q r)) 0 (toEnvNum a s))) :pattern ((toEnvNum a (setPstate s q r))))))
(assert (forall ((a State) (s State) (q String))
  (! (= (toEnvNum a (reset s q)) (ite (= a (reset s q)) 0 (toEnvNum a s))) :pattern ((toEnvNum a (reset s q))))))

(define-fun toEnvP ((s State)) Bool ((_ is toEnv) s))

(declare-fun predEnv (State) State)
(assert (= (predEnv emptyState) emptyState))
(assert (forall ((s State) (v String) (w Val))
  (! (= (predEnv (setVar s v w)) (ite (toEnvP s) s (predEnv s))) :pattern ((predEnv (setVar s v w))))))
(assert (forall ((s State))
  (! (= (predEnv (toEnv s)) (ite (toEnvP s) s (predEnv s))) :pattern ((predEnv (toEnv s))))))
(assert (forall ((s State) (q String) (r String))
  (! (= (predEnv (setPstate s q r)) (ite (toEnvP s) s (predEnv s))) :pattern ((predEnv (setPstate s q r))))))
(assert (forall ((s State) (q String))
  (! (= (predEnv (reset s q)) (ite (toEnvP s) s (predEnv s))) :pattern ((predEnv (reset s q))))))

(declare-fun prevProcState (State String) State)
(assert (forall ((p String)) (! (= (prevProcState emptyState p) emptyState) :pattern ((prevProcState emptyState p)))))
(assert (forall ((s State) (v String) (w Val) (p String))
  (! (= (prevProcState (setVar s v w) p) (prevProcState s p)) :pattern ((prevProcState (setVar s v w) p)))))
(assert (forall ((s State) (p String))
  (! (= (prevProcState (toEnv s) p) (prevProcState s p)) :pattern ((prevProcState (toEnv s) p)))))
(assert (forall ((s State) (q String) (r String) (p String))
  (! (= (prevProcState (setPstate s q r) p)
        (ite (and (= p q) (not (= (getPstate s p) r))) s (prevProcState s p)))
     :pattern ((prevProcState (setPstate s q r) p)))))
(assert (forall ((s State) (q String) (p String))
  (! (= (prevProcState (reset s q) p) (prevProcState s p)) :pattern ((prevProcState (reset s q) p)))))

(declare-fun ltime (State String) Int)
(assert (forall ((p String)) (! (= (ltime emptyState p) 0) :pattern ((ltime emptyState p)))))
(assert (forall ((s State) (v String) (w Val) (p String))
  (! (= (ltime (setVar s v w) p) (ltime s p)) :pattern ((ltime (setVar s v w) p)))))
(assert (forall ((s State) (p String))
  (! (= (ltime (toEnv s) p) (+ (ltime s p) 100)) :pattern ((ltime (toEnv s) p)))))
(assert (forall ((s State) (q String) (r String) (p String))
  (! (= (ltime (setPstate s q r) p) (ite (= p q) 0 (ltime s p))) :pattern ((ltime (setPstate s q r) p)))))
(assert (forall ((s State) (q String) (p String))
  (! (= (ltime (reset s q) p) (ite (= p q) 0 (ltime s p))) :pattern ((ltime (reset s q) p)))))
(define-fun constants ((s State)) Bool (= (getVarVal s "#open_time" pnil) (ValNat 600000)))
(define-fun extra_states_CarController ((s State)) Bool (forall ((s1 State)) (=> (and (toEnvP s1) (substate s1 s)) (or (= (getPstate s1 "CarController") "waitingForCar") (= (getPstate s1 "CarController") "waitingForCarPassing")))))
(define-fun extra_states_Opening ((s State)) Bool (forall ((s1 State)) (=> (and (toEnvP s1) (substate s1 s)) (or (or (or (= (getPstate s1 "Opening") "opening") (= (getPstate s1 "Opening") "open")) (= (getPstate s1 "Opening") "closing")) (= (getPstate s1 "Opening") "stop")))))
(define-fun req_0 ((s State)) Bool (forall ((sa1 State)) (=> (and (toEnvP sa1) (substate sa1 s)) (not (and (theBool (getVarVal sa1 "out_0" pnil)) (theBool (getVarVal sa1 "out_1" pnil)))))))
(define-fun req_1 ((s State)) Bool (forall ((sa1 State)) (=> (and (toEnvP sa1) (substate sa1 s)) (not (and (theBool (getVarVal sa1 "out_2" pnil)) (theBool (getVarVal sa1 "out_3" pnil)))))))
(define-fun req_2 ((s State)) Bool (forall ((sa1 State)) (=> (and (toEnvP sa1) (substate sa1 s)) (=> (theBool (getVarVal sa1 "inp_1" pnil)) (not (theBool (getVarVal sa1 "out_1" pnil)))))))
(define-fun req_3 ((s State)) Bool (forall ((sa1 State)) (=> (and (toEnvP sa1) (substate sa1 s)) (=> (theBool (getVarVal sa1 "out_2" pnil)) (= (getPstate sa1 "Opening") "open")))))
(define-fun req_4 ((s State)) Bool (forall ((sa1 State)) (=> (and (toEnvP sa1) (substate sa1 s)) (=> (and (exists ((sa2 State)) (and (and (and (and (substate sa2 sa1) (not (= sa2 sa1))) (toEnvP sa2)) (forall ((sa3 State)) (=> (and (and (substate sa2 sa3) (not (= sa2 sa3))) (and (substate sa3 sa1) (not (= sa3 sa1)))) (not (toEnvP sa3))))) (= (getPstate sa2 "Opening") "open"))) (theBool (getVarVal sa1 "inp_1" pnil))) (= (getPstate sa1 "Opening") "open")))))
(define-fun req_5 ((s State)) Bool (forall ((sa1 State)) (=> (and (toEnvP sa1) (substate sa1 s)) (=> (theBool (getVarVal sa1 "out_1" pnil)) (= (getPstate sa1 "Opening") "closing")))))
(define-fun req_6 ((s State)) Bool (forall ((sa1 State)) (=> (and (toEnvP sa1) (substate sa1 s)) (=> (and (exists ((sa2 State)) (and (and (and (and (substate sa2 sa1) (not (= sa2 sa1))) (toEnvP sa2)) (forall ((sa3 State)) (=> (and (and (substate sa2 sa3) (not (= sa2 sa3))) (and (substate sa3 sa1) (not (= sa3 sa1)))) (not (toEnvP sa3))))) (= (getPstate sa2 "Opening") "open"))) (theBool (getVarVal sa1 "inp_1" pnil))) (and (and (and (theBool (getVarVal sa1 "out_2" pnil)) (not (theBool (getVarVal sa1 "out_3" pnil)))) (not (theBool (getVarVal sa1 "out_0" pnil)))) (not (theBool (getVarVal sa1 "out_1" pnil))))))))
(define-fun req_Opening_opening_0 ((s State)) Bool (forall ((sa1 State)) (=> (and (and (toEnvP sa1) (substate sa1 s)) (= (getPstate sa1 "Opening") "opening")) (not (theBool (getVarVal sa1 "out_1" pnil))))))
(define-fun req_Opening_open_0 ((s State)) Bool (forall ((sa1 State)) (=> (and (and (toEnvP sa1) (substate sa1 s)) (= (getPstate sa1 "Opening") "open")) (and (and (and (not (theBool (getVarVal sa1 "out_0" pnil))) (not (theBool (getVarVal sa1 "out_1" pnil)))) (theBool (getVarVal sa1 "out_2" pnil))) (not (theBool (getVarVal sa1 "out_3" pnil)))))))
(define-fun req_Opening_closing_0 ((s State)) Bool (forall ((sa1 State)) (=> (and (and (toEnvP sa1) (substate sa1 s)) (= (getPstate sa1 "Opening") "closing")) (and (and (not (theBool (getVarVal sa1 "out_0" pnil))) (not (theBool (getVarVal sa1 "out_2" pnil)))) (theBool (getVarVal sa1 "out_3" pnil))))))
; The base lemmas: facts about the state model that hold of every condition.
;
; Each one is a lemma of the same name proved in ReflexLemmas.thy, so assuming it adds
; nothing Isabelle does not already know. They are a separate layer because quantified
; facts cost the solver time: a condition is first tried without them.

; substate_refl
(assert (forall ((s State)) (! (substate s s) :pattern ((substate s s)))))
; substate_trans
(assert (forall ((a State) (b State) (c State))
  (! (=> (and (substate a b) (substate b c)) (substate a c))
     :pattern ((substate a b) (substate b c)))))
; substate_asym
(assert (forall ((a State) (b State))
  (! (=> (and (substate a b) (substate b a)) (= a b)) :pattern ((substate a b) (substate b a)))))
; substate_total
(assert (forall ((a State) (b State) (s State))
  (! (=> (and (substate a s) (substate b s)) (or (substate a b) (substate b a)))
     :pattern ((substate a s) (substate b s)))))
; emptyState_substate
(assert (forall ((s State)) (! (substate emptyState s) :pattern ((substate emptyState s)))))
; toEnvNum_id
(assert (forall ((s State)) (! (= (toEnvNum s s) 0) :pattern ((toEnvNum s s)))))
; toEnvNum3
(assert (forall ((a State) (b State) (c State))
  (! (=> (and (substate a b) (substate b c)) (= (toEnvNum a c) (+ (toEnvNum a b) (toEnvNum b c))))
     :pattern ((toEnvNum a c) (substate a b) (substate b c)))))
; predEnv_substate
(assert (forall ((s State)) (! (substate (predEnv s) s) :pattern ((predEnv s)))))
; substate_eq_or_predEnv
(assert (forall ((a State) (b State))
  (! (=> (and (substate a b) (toEnvP a)) (or (= a b) (substate a (predEnv b))))
     :pattern ((substate a b) (predEnv b)))))
; toEnvNum and ltime are nats.
(assert (forall ((a State) (b State)) (! (>= (toEnvNum a b) 0) :pattern ((toEnvNum a b)))))

; ltime counts the clock from zero: it is a nat, and ltime_mult of the program theory
(assert (forall ((s State) (p String)) (! (and (>= (ltime s p) 0) (= (mod (ltime s p) 100) 0)) :pattern ((ltime s p)))))
(declare-const st0 State)
(declare-const st1 State)
(declare-const inp_0 Bool)
(declare-const st2 State)
(declare-const inp_1 Bool)
(declare-const st3 State)
(declare-const inp_2 Bool)
(declare-const st4 State)
(declare-const inp_3 Bool)
(declare-const st5 State)
(declare-const st6 State)
(declare-const st7 State)
(declare-const st8 State)
(declare-const st9 State)
(declare-const st10 State)
(declare-const st11 State)
(declare-const st12 State)
(declare-const st13 State)
(declare-const st14 State)
(declare-const st15 State)
(declare-const st_final State)
(assert (! (constants st0) :named h_base_inv_constants))
(assert (! (req_0 st0) :named h_base_inv_req_0))
(assert (! (req_1 st0) :named h_base_inv_req_1))
(assert (! (req_2 st0) :named h_base_inv_req_2))
(assert (! (req_3 st0) :named h_base_inv_req_3))
(assert (! (req_4 st0) :named h_base_inv_req_4))
(assert (! (req_5 st0) :named h_base_inv_req_5))
(assert (! (req_6 st0) :named h_base_inv_req_6))
(assert (! (req_Opening_opening_0 st0) :named h_base_inv_req_Opening_opening_0))
(assert (! (req_Opening_open_0 st0) :named h_base_inv_req_Opening_open_0))
(assert (! (req_Opening_closing_0 st0) :named h_base_inv_req_Opening_closing_0))
(assert (! (extra_states_CarController st0) :named h_base_inv_extra_states_CarController))
(assert (! (extra_states_Opening st0) :named h_base_inv_extra_states_Opening))
(assert (! (toEnvP st0) :named h_st0_boundary))
(assert (! (= st1 (setVarVal st0 "inp_0" pnil (ValBool inp_0))) :named h_st1))
(assert (! (= st2 (setVarVal st1 "inp_1" pnil (ValBool inp_1))) :named h_st2))
(assert (! (= st3 (setVarVal st2 "inp_2" pnil (ValBool inp_2))) :named h_st3))
(assert (! (= st4 (setVarVal st3 "inp_3" pnil (ValBool inp_3))) :named h_st4))
(assert (! (= (getPstate st4 "CarController") "waitingForCar") :named h_st4_state))
(assert (! (theBool (getVarVal st4 "inp_0" pnil)) :named h_st4_condition_0))
(assert (! (not (theBool (getVarVal st4 "out_2" pnil))) :named h_st4_condition_1))
(assert (! (= st5 (setPstate st4 "Opening" "opening")) :named h_st5))
(assert (! (= st6 (setPstate st5 "CarController" "waitingForCarPassing")) :named h_st6))
(assert (! (= st7 (reset st6 "CarController")) :named h_st7))
(assert (! (= (getPstate st7 "Opening") "opening") :named h_st7_state))
(assert (! (= st8 (setVarVal st7 "out_0" pnil (ValBool true))) :named h_st8))
(assert (! (= st9 (setVarVal st8 "out_1" pnil (ValBool false))) :named h_st9))
(assert (! (theBool (getVarVal st9 "inp_2" pnil)) :named h_st9_condition_2))
(assert (! (= st10 (setVarVal st9 "out_0" pnil (ValBool false))) :named h_st10))
(assert (! (= st11 (setVarVal st10 "out_3" pnil (ValBool false))) :named h_st11))
(assert (! (= st12 (setVarVal st11 "out_2" pnil (ValBool true))) :named h_st12))
(assert (! (= st13 (setPstate st12 "Opening" "open")) :named h_st13))
(assert (! (= st14 (reset st13 "Opening")) :named h_st14))
(assert (! (= st15 (toEnv st14)) :named h_st15))
(assert (! (= st_final st15) :named h_st_final))
(assert (! (not (req_Opening_opening_0 st_final)) :named goal))
(check-sat)
(get-model)
