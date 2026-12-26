# 10個の観測行列を読み込む、最終試食用の独立な検算です。
using DelimitedFiles, Statistics, LinearAlgebra
base = joinpath(@__DIR__, "results")
rows = readdlm(joinpath(base, "aligned_observations.csv"), ',', Float64)
@assert size(rows) == (60,6)
aligned_observations = [(structure=rows[(i-1)*6+1:i*6, :],) for i in 1:10]
final_logos = mean([obs.structure for obs in aligned_observations])
@assert isapprox(final_logos, readdlm(joinpath(base, "final_logos.csv"), ',', Float64); atol=1e-12,rtol=0)
effect = (final_logos * final_logos)[6,2]
@assert isapprox(effect, -0.20031169701781143; atol=1e-12)
println("ケース62　6から2への二段先の影響 = ", effect)
print("宣言するには Enter を押してください。")
flush(stdout)
if !isempty(readline(stdin; keep=true))
    println("\n--- 最終試食リザルト ---")
    println("定着した真理のカタチ: $final_logos")
    println("「AionとKairos、二つの視点から一つの構造が見えましたわ。はい。だで。」")
end
