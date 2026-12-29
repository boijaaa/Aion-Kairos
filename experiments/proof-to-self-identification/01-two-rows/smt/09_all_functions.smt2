; Standalone counterexample query. Counts are NOT assumed sorted.
(set-logic QF_LIA)
(declare-const u Int)
(declare-const a Int)
(declare-const b Int)
(declare-const c Int)
(declare-const k Int)
(declare-const j Int)
(define-fun lo ((p Int) (q Int)) Int (ite (<= p q) p q))
(define-fun hi ((p Int) (q Int)) Int (ite (>= p q) p q))
(define-fun mag ((p Int)) Int (ite (< p 0) (- p) p))
(define-fun s () Int (+ a b c))
(define-fun n () Int (+ u s))
(define-fun x () Int (lo a (lo b c)))
(define-fun z () Int (hi a (hi b c)))
(define-fun m () Int (- s x z))
(define-fun t () Int (div s 3))
(define-fun r () Int (mod s 3))
(define-fun ks () Int (hi 1 (lo (div (+ s 1) 3) (div n 3))))
(assert (and (>= u 0) (>= a 0) (>= b 0) (>= c 0) (>= n 3)))
(assert (and (>= k 1) (<= (* 3 k) n) (>= j 1)))
; D sums surpluses. C tries all three choices of the frozen row.
(define-fun D ((i Int)) Int
  (+ (hi 0 (- (* 3 i) s)) (hi 0 (- a i)) (hi 0 (- b i)) (hi 0 (- c i))))
(define-fun side ((w Int) (v Int) (p Int) (q Int)) Int
  (hi (+ w v) (+ p q)))
(define-fun C ((i Int)) Int
  (let ((w (mag (- (* 3 i) s))) (p (mag (- a i)))
        (q (mag (- b i))) (v (mag (- c i))))
    (lo (side w p q v) (lo (side w q p v) (side w v p q)))))
(define-fun penalty () Int (- (C ks) (D ks)))
(define-fun predicted () Int
  (ite (= s 0) 1
    (ite (= r 0) 0
      (ite (= r 1) (ite (< m t) 1 0)
        (ite (= u 0) (lo 2 (hi 0 (- t m))) (ite (> m (+ t 1)) 1 0))))))
(define-fun e () Int (- (* 3 ks) s))
(define-fun regular () Bool
  (or (and (>= e j) (>= m (+ ks j)))
      (and (<= e (- j)) (<= m (- ks j)))))
(define-fun threshold () Bool (or regular (<= z (- ks j))))
; Expected: unsat
(assert (not (let ((target (>= (- (C k) (D k)) j))) (and
  (= target (or (>= (- x k) j) (or (<= (- z k) (- j)) (or (and (>= (- (* 3 k) s) j) (>= (- m k) j)) (and (<= (- (* 3 k) s) (- j)) (<= (- m k) (- j)))))))
  (= target (or (>= (- x k) j) (or (<= (- z k) (- j)) (and (or (>= (- (* 3 k) s) j) (<= (- m k) (- j))) (or (<= (- (* 3 k) s) (- j)) (>= (- m k) j))))))
  (= target (or (>= (- x k) j) (or (and (>= (- (* 3 k) s) j) (>= (- m k) j)) (and (<= (- m k) (- j)) (or (<= (- (* 3 k) s) (- j)) (<= (- z k) (- j)))))))
  (= target (or (>= (- x k) j) (and (or (>= (- (* 3 k) s) j) (<= (- m k) (- j))) (or (<= (- (* 3 k) s) (- j)) (or (>= (- m k) j) (<= (- z k) (- j)))))))
  (= target (or (>= (- x k) j) (or (and (<= (- (* 3 k) s) (- j)) (<= (- m k) (- j))) (and (>= (- (* 3 k) s) j) (or (>= (- m k) j) (<= (- z k) (- j)))))))
  (= target (or (<= (- z k) (- j)) (or (and (>= (- (* 3 k) s) j) (>= (- m k) j)) (and (<= (- (* 3 k) s) (- j)) (or (>= (- x k) j) (<= (- m k) (- j)))))))
  (= target (or (<= (- z k) (- j)) (and (or (<= (- (* 3 k) s) (- j)) (>= (- m k) j)) (or (>= (- (* 3 k) s) j) (or (>= (- x k) j) (<= (- m k) (- j)))))))
  (= target (or (<= (- z k) (- j)) (or (and (<= (- (* 3 k) s) (- j)) (<= (- m k) (- j))) (and (>= (- m k) j) (or (>= (- (* 3 k) s) j) (>= (- x k) j))))))
  (= target (or (and (>= (- (* 3 k) s) j) (>= (- m k) j)) (and (or (<= (- (* 3 k) s) (- j)) (<= (- z k) (- j))) (or (>= (- x k) j) (<= (- m k) (- j))))))
  (= target (or (and (<= (- (* 3 k) s) (- j)) (<= (- m k) (- j))) (and (or (>= (- (* 3 k) s) j) (>= (- x k) j)) (or (>= (- m k) j) (<= (- z k) (- j))))))
  (= target (and (or (>= (- (* 3 k) s) j) (or (>= (- x k) j) (<= (- m k) (- j)))) (or (<= (- (* 3 k) s) (- j)) (or (>= (- m k) j) (<= (- z k) (- j))))))
  (= target (or (and (>= (- (* 3 k) s) j) (or (>= (- m k) j) (<= (- z k) (- j)))) (and (<= (- (* 3 k) s) (- j)) (or (>= (- x k) j) (<= (- m k) (- j))))))
  (= target (or (and (>= (- m k) j) (or (>= (- (* 3 k) s) j) (>= (- x k) j))) (and (<= (- m k) (- j)) (or (<= (- (* 3 k) s) (- j)) (<= (- z k) (- j))))))))))
(check-sat)
