# Calibration dossier for radiometer uncertainty service

This dossier contains public radiometry calibration material normalized into markdown for the service contract. It is intentionally long because calibration workers need to preserve context about uncertainty propagation, spectral responsivity, and spectral irradiance measurement practices.



## Source: Uncertainty Propagation for NIST Visible Spectral Standards

```text
                                             Volume 109, Number 3, May-June 2004
               Journal of Research of the National Institute of Standards and Technology

                                     [J. Res. Natl. Inst. Stand. Technol. 109, 305-318 (2004)]




         Uncertainty Propagation for NIST Visible
                    Spectral Standards


Volume 109                                                 Number 3                                                     May-June 2004


James L. Gardner                           Uncertainties in the NIST spectral stan-              ed through working standards to calibrated
                                           dards for detectors and sources in the visi-          artifacts. Spectral irradiance calibrations
CSIRO National Measurement                 ble wavelength range are propagated from              are generally provided at a limited number
Laboratory                                 the high accuracy cryogenic radiometer                of wavelengths. Interpolation, rather than
                                           measurements, taking correlations into                fitting, is recommended for the interpola-
Lindfield, Australia 2070                  account at every stage. Partial correlations          tion of NIST-provided spectral irradiance
                                           between spectral values at different wave-            values.
                                           lengths, important for subsequent radio-
jim.gardner@csiro.au
                                           metric calculations, are estimated.
                                           Uncertainty propagation through fitting               Key words: irradiance; radiometry;
                                           and through transfer spectral measure-                responsivity; uncertainty.
                                           ments is described in detail. Detector
                                           uncertainties are propagated through the
                                           spectral comparator facility for external             Accepted: June 1, 2004
                                           calibrations and for internal photometric
                                           quantities. Uncertainties in spectral irradi-
                                           ance are derived for the detector-based
                                           temperature determination, then propagat-             Available online: http://www.nist.gov/jres




1.    Introduction                                                   wavelengths and then apply either interpolation or
                                                                     fitting techniques to cover the complete range. New
   Radiometric calibrations of spectral responsivity or              values generated from the limited set are then corre-
spectral irradiance at particular wavelengths are                    lated through dependence on the common input set. A
required for a number of applications. Standards for                 thorough propagation of uncertainties requires this cor-
these quantities are provided to external customers and              relation to be taken into account when spectral values
used internally in deriving reference values for such                are combined, a common practice in radiometry.
quantities as color, correlated color temperature and                Accurate estimate of the uncertainties resulting from
distribution temperature. Most of the national laborato-             the assumptions made in modeling the measurement
ries provide such calibrations in spectral ranges from               and transfer process, rather than an over-estimate,
the ultra-violet to infrared regions. Primary standards in           increases the chance of detecting systematic compo-
radiometry are increasingly detector-based, traced                   nents that may have been overlooked. The National
ultimately to power or irradiance measurements made                  Institute of Standards and Technology (NIST) methods
with a cryogenic radiometer. While some laboratories                 and procedures in radiometry and photometry are
operate such devices at the exit of a monochromator, or              described in detail in the Special Publication SP250
with laser-based sources tunable over a wide wave-                   series [1-3]. Some of the descriptions of the traceabili-
length range, it is both time-consuming and expensive                ty paths are now dated, and none provide an estimate of
to cover all the wavelengths at which reference meas-                the partial correlations in the reported spectral quanti-
urements may be required; most national metrology                    ties required for a modern uncertainty calculation when
 institutes provide measurements at a limited number of              combining values in spectral integrals.



                                                               305


                                                         Volume 109, Number 3, May-June 2004
                  Journal of Research of the National Institute of Standards and Technology


   Standards for spectral quantities (spectral irradiance                          is a row vector of sensitivity coefficients (superscript T
and spectral responsivity) at NIST are currently based                             indicates the transpose) and
on absolute detector measurements at a limited number
of wavelengths. Spectral responsivity measurements                                                       U x = u ( xi , x j )               (4)
are used to calibrate the response of a filter radiometer,
in turn used to estimate the temperature of a black-body                           is the symmetric N × N variance-covariance matrix
radiator and hence provide the reference standard for                              with variance of the input quantities (square of the
spectral irradiance measurements. These reference                                  uncertainty) in diagonal elements, and the covariance
standards, both for detectors and sources, are trans-                              between input quantities elsewhere. Knowledge of the
ferred to working standards for external calibrations,                             sensitivity coefficients and the variance-covariance
and used internally in deriving reference standards for                            matrix is sufficient to propagate the uncertainty to any
photometric and colorimetric measurements. Following                               output quantity that is formed by combining the input
a section on the basic principles, this paper considers                            quantities. The covariance between any two quantities
uncertainty propagation through the spectral measure-                              y1, y2 that depend on the same set of input quantities
ment chain at NIST, concentrating on the visible- and                              is found by including the two sensitivity vectors in
near-visible- wavelength ranges. Interpolation alterna-                            Eq. (3), i.e.,
tives for users of NIST-provided values of spectral
irradiance are discussed. The final section considers the                                            u ( y1 , y2 ) = f x TU x g x               (5)
alternatives of fitting and interpolation where tunable
lasers are used to give effectively continuous coverage                            where y1 = f (x1, x2, ..xN) and y2 = g(x1, x2, ..xN) have
through the spectral range of interest.                                            different functional dependencies on the input quanti-
                                                                                   ties. In the sections below, no distinction will be made
2.    Uncertainty Propagation                                                      between variance and covariance; variance is taken as
2.1   Basic Principles                                                             the covariance of a quantity with itself.
                                                                                      It is often useful to describe correlations in terms of
   Uncertainty propagation is described in detail in the                           correlation coefficients. These are defined by
ISO Guide to the Expression of Uncertainty in
                                                                                                                        u ( y1 , y2 )
Measurement [4]. The uncertainty in a quantity y                                                     r ( y1 , y2 ) =
formed by combining N measured quantities xi through                                                                   u ( y1 )u ( y2 )
                                                                                                                                            ,   (6)
the relationship y = f (x1,x2, xN ) is given by                                                            urel ( y1 , y2 )
                                                                                                     =
                                                                                                         urel ( y1 )urel ( y2 )
              N           2            N       N
                    ∂f  2                         ∂f ∂f
 u 2 ( y) =   ∑    
              i =1 
                     ∂x
                         
                       i 
                           u ( xi ) +  ∑∑           ∂
                                      i = 1 j ≠i = 1 i
                                                      x ∂xj
                                                            u( xi , xj ) ,         where urel(y1, y2) is the relative covariance, that is, the
                                                                                   covariance u(y1, y2) divided by the product y1 y2 and
                                                                                   urel(y1), urel(y2) are the familiar relative uncertainties in
                                                                       (1)
                                                                                   y1, y2, respectively.
where u(xi) is the uncertainty in xi and u(xi, xj) is the
covariance between xi and xj. For independent input
                                                                                   2.2   Fitting
quantities, the covariance between pairs of variables is
zero and Eq. (1) reduces to the “sum of squares” com-                                 Fitting is a two-stage process frequently applied to
monly applied. The derivatives ∂f/∂xi are sensitivity                              estimate a functional form that represents the relation-
coefficients for the dependence of y on the various                                ship between a limited set of input quantities (one
measured quantities. Given that u2(xi) = u(xi, xi), Eq. (1)                        dependent, the other independent and usually repre-
can be expressed as                                                                senting wavelength in radiometry) and then to use this
                                                                                   function to calculate the dependent value at other
                          u 2 ( y) = f x TU x f x ,                    (2)         independent values. Uncertainty propagation through
                                                                                   Eq. (5) is applied to each of these stages.
where                                                                                 Suppose we have a set of N values yi each dependent
                                                                       (3)         on the wavelength λi and the P parameters aj where the
                          ∂f                                                      values yi are assumed to be represented by the function
                                     ∂f            ∂f 
                  f xT =                    ..       
                          ∂x1       ∂x2          ∂xN                                                         yi' = f ( a1 ..aP ; λi ) .       (7)


                                                                             306


                                                      Volume 109, Number 3, May-June 2004
                Journal of Research of the National Institute of Standards and Technology


Estimates of the values of the parameters aj are found                       The covariance between any two calculated values yk.
by least-squares minimization of                                             ym at wavelengths λk , λm is given from Eq. (5) similarly
                                                                             scaled as
               χ 2 = ∑ i (yi' − yi )
                                     2
                                         (N − P ) .              (8)                                     ∂f    
                                                                                                                         T
                                                                                                                       ∂f     
                                                                                             (         )
                                                                              u 2 ( yk , ym ) = 1 + χ 2 
                                                                                                          ∂a
                                                                                                             |λ  U a 
                                                                                                         i k          ∂ a
                                                                                                                       i m
                                                                                                                            |λ  . (12)
Once the parameter estimates are found, it is possible
to calculate the sensitivity coefficients representing                       Equations (11) and (12) provide the complete variance-
the dependence of each parameter aj on each of the                           covariance matrix for values of a spectral distribution
input quantities yi, either numerically or by direct dif-                    obtained by fitting.
ferentiation [5]. Hence the variance-covariance matrix
Ua = [u(ai, aj)] of the parameters (correlated through
                                                                             2.3     Interpolation
dependence on the common set of input quantities) is
calculated through Eq. (5).                                                     Where data are available at sufficient points to define
   The minimization is improved by weighting the                             a distribution known (or suspected) to be smooth, direct
terms of Eq. (8) by the inverse of the variance of the                       interpolation is an alternative to fitting. This is dis-
input yi values. A complication here is that these input                     cussed in detail elsewhere [8]. Interpolation provides a
quantities may be correlated through systematic errors                       mathematical means of estimating new values from a
in the measurement process, or through a common                              set of input values. Sensitivity coefficients for the
dependence on other quantities. Commercial programs                          dependence of the new values on the input values can
performing least-squares minimization can usually                            be estimated either numerically or by differentiation of
handle input values with differing uncertainties, but not                    the relationship defining them in terms of the original
those that may be correlated. Woeger [6] has described                       values. Hence uncertainties in the new values, and
a technique that propagates uncertainties including                          correlations between them, can be propagated through
input correlations, with Eq. (8) redefined as minimizing                     Eq. (5).

                   χ 2 = M TU x − 1M /( N − P)                   (9)
                                                                             2.4     Propagation of Covariance Through a
                                                                                     Spectral Transfer
where M is a vector of the ( yi' − yi ) terms
                                            shown in
Eq. (8).                                                                       Once reference standards are established, spectral
   We can now calculate the value for the quantity yk at                     comparison is used to transfer values to secondary
wavelength λk through Eq. (7) and its uncertainty                            or working standards, and similarly from these to
through Eq. (2),                                                             particular artifacts. In general terms the transfer process
                                                                             can be written as
                                 T
           2         ∂f          ∂f                                                                    Qi = ti Ri                      (13)
         u ( yk ) =     |λ  U a     |λ  .                  (10)
                     ∂ai k       ∂ai k                                   where Qi represents the transferred spectral quantity at
                                                                             the ith wavelength, Ri is the reference value and ti is the
Equation (10) is the uncertainty propagated from                             transfer factor. Provided there is no correlation between
the input, independent of the quality of the fit. The                        the transfer measurement and method used to obtain the
“goodness” of the fit is represented by the value of χ 2                     reference value, the relative uncertainty in the value of
of Eq. (9), in which the (N-P) term is the number of                         the transferred quantity is given by
degrees of freedom. For a set of data well-described by
the chosen fitting function, χ 2 ≈ 1 [7]; it is a measure of                                      2
                                                                                                 urel          2
                                                                                                      (Qi ) = urel ( ti ) + urel2 ( Ri )   (14)
the ratio of the variance of the fit to that of the input
values. We can include uncertainty due to the choice of
fitting function by scaling the variance calculated in
                                                                             2.4.1    Uncorrelated Transfer Measurements
Eq. (10) as
                                   T
                                                                                If systematic errors and hence correlations in the
                         ∂f          ∂f    
   2
           (
 u ( yk ) = 1 + χ   2
                        )
                            |λ  U a 
                         ∂ai k 
                                           |λ  .
                                       ∂ai k 
                                                               (11)
                                                                             transfer measurements at different wavelengths are
                                                                             negligible, the covariance between two values Qi, Qj is
                                                                             given by



                                                                       307


                                                                     Volume 109, Number 3, May-June 2004
                    Journal of Research of the National Institute of Standards and Technology


                                   ∂Qi ∂Q j                                                      where the gain of an amplifier used in the recording
                u (Qi , Q j ) =             u( Ri , Rj )
                                   ∂Ri ∂R j                                         (15)         path for the test artifact drifts in a linear fashion as the
                                                                                                 wavelength range is stepped during a spectral transfer,
                = ti t j u ( Ri , R j ) .                                                        but the amplifier used in the reference artifact path is
                                                                                                 stable. Then the transfer ratio contains a multiplying
The relative covariance between the values Qi, Qj                                                term
remains the same as that between the values Ri, Rj for                                                               ti = 1 + k (λ i − λ1 )              (20)
i ≠ j. The variance of both Qi and Qj is increased
[through Eq. (14)] and it is readily shown that the                                              where k is the relative change in the gain during the
correlation coefficient between the spectral values                                              measurement. The covariance between wavelengths
Qi, Qj, defined in Eq. (6), is given by                                                          for this factor is
                                                                                                                                   ∂t ∂t j 2
                                            r ( Ri , R j )                                                          u (ti , t j ) = i     u ( k)
    r (Qi , Q j ) =                                                           ,     (16)                                           ∂k ∂k                (21)
                              urel 2 (ti )      urel 2 (t j )                                                   = (λ i − λ1 )(λ j − λ1 )u 2 ( k ) .
                          1 +    2          1 +     2
                                                                 
                           urel ( Ri )   u rel ( R j )                                   The correlation coefficient between wavelengths for
                                                                                                 this factor is
showing that as the transfer uncertainty increases in                                                                            u (ti , t j )
each comparison stage, the correlation between pairs of                                                         r (ti , t j ) =
                                                                                                                                u (ti )u (t j )
spectral values is decreased.
                                                                                                                        (λ i − λ1 )( λ j − λ1 )u 2 ( k )         (22)
                                                                                                                  =
2.4.2     Correlated Transfer Measurements                                                                            (λ i − λ1 )u( k )( λ j − λ1 ) u( k)

  Where the transfer measurements are themselves                                                                  = +1.
correlated between wavelengths, Eq. (15) becomes                                                 and the contribution to the relative covariance is
               ∂Q ∂Q j                ∂ Q ∂Q j
u (Qi , Q j ) = i       u( Ri , Rj ) + i       u( ti , tj )                                                                                u (ti )u (t j )
               ∂Ri ∂R j               ∂ti ∂t j              (17)                                                      urel (ti , t j ) =                     .   (23)
                                                                                                                                                ti t j
= ti t j u ( Ri , R j ) + Ri R j u(ti , t j ) .

The relative covariance propagates in a manner analogous                                         If all of the correlation coefficients for this term are +1,
to Eq. (14),                                                                                     Eq. (1) shows that the contribution of this effect to the
                                                                                                 uncertainty of a linear combination of the values at
             urel (Qi , Q j ) = urel ( ti , t j ) + urel ( Ri , Rj ) .              (18)
                                                                                                 different wavelengths can be found by adding linearly
                                                                                                 the uncertainties at each wavelength, weighted by the
The correlation coefficient between the spectral values                                          appropriate sensitivity coefficient.
Qi, Qj is given by                                                                                  Caution must be applied in using linear sums (or
                                                                                                 differences) for combining uncertainty components
                      urel (ti )urel (t j )                                                      over wavelength where there is a single influence
                                                 r (ti , t j ) + r ( Ri , R j )
                    urel ( Ri )urel ( R j )                                                      factor, because the sensitivity coefficients (the deriva-
 r (Qi , Q j ) =                                                                  . (19)         tives) of Eq. (21) may change sign through the
                              urel 2 (ti )      urel 2 (t j )                                spectrum. For example, consider transfer calibration of
                          1 +    2          1 +     2
                                                                 
                          urel ( Ri )   u rel ( R j )                                    the spectral responsivity of a detector where the wave-
                                                                                                 length setting of a monochromator has a fixed offset ∆
Equation (18) extends to any series of multiplicative                                            from the true value at which the reference detector
factors contributing to the transfer. The individual                                             responsivity R0 is known and the test detector respon-
uncertainties may be multiplied to determine the                                                 sivity R is required. At each wavelength λ , the transfer
covariance, then added in the relative form of Eq. (18)                                          term of Eq. (13) can be written as
to determine the total relative covariance.
   Where a factor depends upon a single component,                                                                           GSλ + ∆ Rλ + ∆
                                                                                                                 tλ + ∆ =                                        (24)
the magnitude of the correlation component for that
                                                                                                                             Sλ + ∆ R0,λ +∆
factor is unity. As an example, consider a measurement


                                                                                           308


                                                           Volume 109, Number 3, May-June 2004
                Journal of Research of the National Institute of Standards and Technology


where Sλ is the spectral power incident on the detector                          the range 406 nm to 920 nm was fitted to a model
and G represents amplifier gain differences.                                     of silicon quantum efficiency; the fitted parameters
Now                                                                              were then used to calculate the responsivity at any
                                                                                 wavelength within the measurement range. The analy-
                                           1 dRλ                    (25)         sis process used by Gentile et al. is repeated here, but
                 Rλ + ∆ = Rλ (1 +                ∆)
                                          Rλ dλ                                  with correlations included in the uncertainty propaga-
                                                                                 tion and estimated between responsivity values at
and it follows that to first order,                                              different wavelengths.
                                                                                    Gentile et al. determined the oxide thickness of the
                   1 dR     1 dR0,λ                                          silicon photodiodes in the trap detector to be 28.05 nm
                          λ
     tλ + ∆ = tλ  1 +     −         ∆ .                         (26)
                   Rλ dλ R0,λ d λ                                            (± 0.42 nm) by fitting measured values of reflectance at
                                     
                                                                                 3 wavelengths, as an average over two traps and where
The covariance between values of the transfer at wave-                           the uncertainty in the thickness was expanded to
lengths denoted by i and j is given by                                           include a lack-of-fit component. This thickness was
                                                                                 used to calculate the reflectance of the trap Rt at any
                                     ∂ti + ∆ ∂t j + ∆ 2             (27)         wavelength from knowledge of the complex refractive
           u (ti + ∆ , t j + ∆ ) =                   u ( ∆) .
                                      ∂∆ ∂∆                                      indices of silicon and silicon dioxide [10]. The uncer-
                                                                                 tainty in each value of Rt is calculated from the sensi-
Substituting Eq. (26) gives                                                      tivity coefficient of reflectance vs thickness (deter-
                                                                                 mined numerically). All of the reflectance values are
                        1 dRi   1 dR0,i 
u (ti , t j ) = ti t j        −                                                fully correlated, depending only on the oxide thickness.
                        Ri dλ R0,i dλ                                        All of the sensitivity coefficients are negative in the
                  1 dR j                                                        wavelength range covered here, and hence the correla-
                            1 d R0, j  2                           (28)         tion coefficient between wavelengths is +1, from which
                         −            u (∆) .
                  R j dλ R0, j d λ                                           we can calculate the covariance matrix for Rt.
                                                                                    The responsivity measurements from HACR are
and the correlation coefficients for t given by                                  simply scaled to external quantum efficiency ne [9].
                                       u (ti , t j )                             These measurements are correlated, through the wave-
                 r (ti , t j ) =                                    (29)         length-independent components in the measurement of
                                     u 2 (ti )u 2 (t j )                         optical power with the cryogenic radiometer. Each
                                                                                 value of ne can be written in the form
may be +1 or -1 depending on the signs of the relative
                                                                                                                ne,i = mi m                    (30)
slopes in Eq. (28). A wavelength offset of 0 nm
(± 0.5 nm), caused by uneven illumination of the                                 where i denotes wavelength, mi is the combined
grating of a monochromator, is sufficient to produce an                          independent measurement components and m is the
uncertainty of order 0.1 % in the calibration of the                             common component. The covariance between values at
luminous response of a photometer if the reference                               wavelengths i, j is
detector is a silicon trap.                                                                                        ∂n ∂ne, j 2
   In practice, it is convenient to propagate uncertain-                                      u ( ne, i , ne, j ) = e, i    u ( m)
                                                                                                                    ∂m ∂m
ties through a measurement process using Eq. (14) and
                                                                                              = mi m j u 2 (m) .                   (31)
Eq. (18) and to calculate correlation coefficients at any
stage using Eq. (6) in its relative form.                                        The correlation coefficient is given by
                                                                                                                        mi m j u 2 (m)
3.    NIST Primary Standard for Spectral                                                         r (ne,i , ne, j ) =
      Responsivity                                                                                                     u ( ne, i )u( ne, j )
                                                                                                               2
                                                                                                            u ( m)                             (32)
   Visible and near-visible spectral resonsivity meas-                                           =             rel

                                                                                                     urel (ne, i )urel ( ne, j )
urements at NIST are based on the High Accuracy
Cryogenic Radiometer (HACR). Realization of the                                  and it is estimated from the values given by Gentile et
spectral responsivity scale at different wavelengths is                          al. in their Table 2. The total uncertainties from that
described in detail in Gentile et al. [9] The responsivity                       table are reproduced here in Table 1, along with the
of a silicon trap-detector measured at 9 wavelengths in                          common uncertainty component at each wavelength


                                                                           309


                                                                         Volume 109, Number 3, May-June 2004
                      Journal of Research of the National Institute of Standards and Technology


and the correlation coefficients for the external quan-                                                 sufficiently significant to modify the corresponding
tum efficiency derived through Eq. (32).                                                                values for ne.
   The internal quantum efficiency at each wavelength                                                      The values of the internal quantum efficiency were
is given from ne and the reflectance as                                                                 fitted to the model discussed by Gentile et al.,

                                                                                                                            (           )             (                 )
                                               ne                                                                     1 − Pf               1 − Pr
                                     ni =           .                                    (33)            ni = Pf +           1 − e−α T −            e −α T − e −α D
                                             1 − Rt                                                                    αT                α ( D − T)
Measurements of ne and Rt are uncorrelated and it                                                                                                                (35)
follows that the covariance between values of ni at                                                     where α is the wavelength-dependent absorption
different wavelengths is given by                                                                       coefficient of silicon and the parameters Pf , Pr , T, and
                                                                                                        D can be related to the structure of the silicon photo-
                               u ( ne, i , ne, j )           ne, i ne, j u( Rt, i , Rt, j )             diodes used in the trap detector. The data for the inter-
  u ( ni ,i , ni , j ) =                               +                                      .
                           (1 − Rt, i )(1 − Rt, j )        (1 − Rt, i ) 2 (1 − Rt, j ) 2                nal quantum efficiency were first fitted unweighted,
                                                                                         (34)           then weighted using the generalized Newton-Raphson
                                                                                                        technique of Woeger [6]. In this case, weighting makes
Uncertainties and correlation coefficients for ni are                                                   little difference to the parameter values as all the values
given in Table 2. It is only at the shortest wavelengths                                                of the quantum efficiency are similar and not greatly
that the uncertainty of the reflectance value is                                                        different from unity.

Table 1. Total relative standard uncertainty, common relative standard uncertainty in values of the external quantum efficiency of trap T2 at the
measurement wavelengths, and the correlation coefficient between the values at the different wavelengths

                             Total             Common
  Wavelength               uncertainty         uncertainty
    (nm)                     (%)                  (%)                                                            Correlation coefficients

   406.74                    0.027                   0.021              1.00          0.56         0.52        0.40       0.37       0.46    0.54     0.23       0.22
   441.57                    0.028                   0.021                            1.00         0.51        0.39       0.36       0.45    0.52     0.22       0.21
   487.99                    0.030                   0.021                                         1.00        0.36       0.34       0.42    0.49     0.21       0.19
   514.53                    0.039                   0.021                                                     1.00       0.26       0.32    0.38     0.16       0.15
   532.08                    0.042                   0.021                                                                1.00       0.30    0.35     0.15       0.14
   632.82                    0.034                   0.021                                                                           1.00    0.43     0.18       0.17
   769.64                    0.029                   0.021                                                                                   1.00     0.22       0.20
   828.30                    0.027                   0.013                                                                                            1.00       0.22
   919.85                    0.029                   0.013                                                                                                       1.00




      Table 2. Standard relative uncertainty of the internal quantum efficiency at the measurement wavelengths and correlation coefficients
      between wavelengths

         Wavelength             Uncertainty
          (nm)                    (%)                                                                   Correlation coefficient
           406.74                   0.034               1              0.65            0.54        0.40         0.37       0.42       0.46     0.21       0.19
           441.57                   0.030                                1             0.54        0.41         0.38       0.44       0.50     0.23       0.21
           487.99                   0.031                                                1         0.38         0.35       0.42       0.49     0.21       0.20
           514.53                   0.039                                                            1          0.27       0.33       0.38     0.17       0.15
           532.08                   0.042                                                                         1        0.3        0.35     0.15       0.14
           632.82                   0.034                                                                                   1         0.43     0.19       0.17
           769.64                   0.029                                                                                               1      0.22       0.20
           828.30                   0.027                                                                                                        1        0.22
           919.85                   0.029                                                                                                                   1




                                                                                                  310


                                                                         Volume 109, Number 3, May-June 2004
                       Journal of Research of the National Institute of Standards and Technology


Table 3 shows the values of the parameters for both fits,
and the uncertainties propagated through the weighted
fit from the uncertainties and correlations of the input
data. It can be seen that the values of (Pf , T) and (Pr , D)
are strongly correlated to each other, but not to values
in the other bracketed set. The value of χ 2 was 0.13,
indicating a good fit of the data to the model. Including
this value in the subsequent uncertainty calculations, as
described above, accounts for variations in the model
in part due to uncertainty in the values of absorption
coefficient as a function of wavelength (in turn depend-
ent on the complex part of the refractive index of
silicon).

Table 3. Fit parameters, their standard uncertainties and correlations                                   Fig. 1. External quantum efficiency ne and its relative standard
for the silicon photodiode internal quantum efficiency                                                   uncertainty (×100) for the visible spectral range propagated from
                                                                                                         HACR measurements on trap T2.
                Un-
              weighted Weighted                                       Correlation
                 fit     fit    Uncertainty                            coefficient                       seen that correlations between near-neighbors are
                                                                                                         strong, and that the correlations vary considerably over
Pf      0.9748   0.9744                        0.0015 1.00 0.93 0.01 -0.08                               the range. Accurate estimation of uncertainty values of
T (µm)  0.281    0.272                         0.029       1.00 0.05 -0.19
                                                                                                         subsequent calculations that combine these measure-
Pr      0.99775 0.99773                        0.00068          1.00 -0.86
D (µm) 27.9     29.1                          17.6                    1.00                               ments needs these partial correlations to be taken into
                                                                                                         account.

   Evaluating derivatives of Eq. (35) with respect to the                                                4.   Working Standards of Spectral
parameters with the value of α for a given wavelength                                                         Responsivity
gives the sensitivity coefficients required for the prop-
agation of uncertainties for and correlations between                                                       The NIST spectral comparator facility is used to
values of internal quantum efficiency ni ; similarly                                                     transfer calibrations from the trap detectors to working
uncertainties and correlations for values of trap                                                        standards, as described in detail in Ref. [3]. Table 7.1 of
reflectance can be propagated through the SiO-Si                                                         Ref. [3] lists the uncertainty components for the work-
model. The values for elements of the variance-covari-                                                   ing standard. These values were used to generate data
ance matrix for external quantum yield ne are then                                                       for the transfer alone. The original components for the
given by                                                                                                 measurement procedure itself, the digital voltmeter
                                                                                                         measurements, wavelength setting (assumed random),
u ( ne, i , ne, j ) =(1− Rt, i )(1− Rt, j) u( ni, i , ni, j ) + ni, i ni, j u( Rt, i , Rt, j ) .         stray light and bandwidth effects were treated as uncor-
                                                                                        (36)             related at the one wavelength and summed in quadra-
                                                                                                         ture. Cubic-spline interpolation was used to interpolate
Figure 1 shows ne and its standard uncertainty for trap                                                  the sum to non-table wavelengths. The amplifier gain
T2 in the visible spectral range; this detector is one of                                                components were assumed fully correlated at the one
two that carry the primary NIST spectral responsivity                                                    wavelength because they are usually measured in the
scales for this region. Relative uncertainties in respon-                                                one system dominated by systematic errors with
sivity, and the correlation coefficients between them,                                                   negligible random uncertainty. As these appear in
are identical to those of the external quantum efficien-                                                 the measurement equation as a ratio, the correlation
cy. Figure 2 is a contour plot of the correlations                                                       coefficient is -1 and the net contribution to the total
between the values at different wavelengths (the unity                                                   uncertainty of a responsivity expressed as a photo-
values of self-correlation have been removed). It can be                                                 current is zero.




                                                                                                   311


                                                  Volume 109, Number 3, May-June 2004
              Journal of Research of the National Institute of Standards and Technology




              Fig. 2. Surface of correlation coefficients for the external quantum efficiency values and uncertainties of Fig.1.
              These same correlations apply to the primary spectral responsivity values.




   Two trap detectors were used to transfer the primary                   by the order of 0.02. If the reported measurement
reference to the NIST working standards. The system-                      is a voltage responsivity, the amplifier uncertainty of
atic errors giving rise to the common uncertainty com-                    0.04 % must be included in the uncertainty propaga-
ponents of Table 1 are not reduced by this process, but                   tion. In such a case, the gain measurements are corre-
the uncorrelated components are reduced by a factor of                    lated between wavelengths; the correlation can be
  2 . Hence the calculation beginning in Sec. 3 to this                   handled as in Sec. 2.4.2.
point was repeated with the data shown in Table 4, in                        An estimate is also made of the uncertainty due to
which the random components have been averaged. It                        long-term drift in the values of the working standards.
should be noted that while this averaging reduces the                     The drift values quoted in Ref. [3] are mostly due to
uncertainty in external quantum efficiency, it increases                  short-term temperature variations. The temperature
the correlation between wavelengths.                                      coefficients for a silicon photodiode [11] are all posi-
   Client calibrations, including NIST internal calibra-                  tive, and so the uncertainty component will be fully
tions, involve application of a second transfer, for                      correlated with a coefficient of +1. It is expected
which the uncertainty is small compared to that of the                    that most systematic effects affecting the long-term
primary reference. The uncertainty after the second                       drift, such as dust accumulation, will be fully corre-
transfer is shown in Fig. 3. The correlation between                      lated with a coefficient of +1. Uncertainty due to
wavelengths after the transfer is little different from                   this drift component is approximately equal to the
that shown in Fig. 2. The main effect of the averaging                    sum of all other non-gain components at visible wave-
is to raise the floor value of the correlation coefficients               lengths.



                                                                    312


                                                    Volume 109, Number 3, May-June 2004
                Journal of Research of the National Institute of Standards and Technology

Table 4. Repeat of the quantities of Table 1, averaged over two trap detectors


                   Total         Common
  Wavelength     uncertainty     uncertainty
    (nm)           (%)              (%)                                           Correlation coefficients

     406.74         0.024           0.021          1.00      0.72       0.69     0.57     0.53        0.63       0.70    0.33   0.31
     441.57         0.025           0.021                    1.00       0.67     0.55     0.52        0.61       0.69    0.32   0.31
     487.99         0.026           0.021                               1.00     0.53     0.50        0.59       0.66    0.31   0.29
     514.53         0.031           0.021                                        1.00     0.41        0.48       0.54    0.26   0.24
     532.08         0.033           0.021                                                 1.00        0.46       0.51    0.24   0.23
     632.82         0.028           0.021                                                             1.00       0.60    0.28   0.27
     769.64         0.025           0.021                                                                        1.00    0.32   0.30
     828.30         0.021           0.013                                                                                1.00   0.35
     919.85         0.022           0.013                                                                                       1.00




                                                                              The procedure to determine spectral irradiance is
                                                                           described elsewhere [12]. The measurement equation
                                                                           for the photocurrent i of the photometer can be written
                                                                           in the form

                                                                                                 i = k ∑ Sn Ln (T )                (37)

                                                                           where Ln is the spectral radiance of a black-body at
                                                                           wavelength λn for temperature T,

                                                                                               G π rBB
                                                                                                    2
                                                                                                       π r 2 (1 + δ )              (38)
                                                                                        k =                           ε ∆λ
                                                                                                       D2

Fig. 3. Relative standard uncertainty for the responsivity of a
                                                                           is a collection of the geometric terms, the emissivity ε
photodetector calibrated against the NIST working standards in the         of the black-body and ∆λ , the wavelength interval
spectral comparator facility.                                              (assumed regular) of the spectral responsivity values
                                                                           Sn. Sensitivity components for the temperature uncer-
                                                                           tainty in terms of the input quantities i, k, and Sn can be
5.     NIST Primary Standard of Spectral                                   found by implicit differentiation of the zero-valued
       Irradiance                                                          function

   The NIST standard of spectral irradiance is a black-                                       f = i / k − ∑ Sn Ln (T )             (39)
body radiator whose operating temperature is calcu-                                                          n

lated from a measurement of irradiance integrated over
a band of wavelengths by a filter radiometer, whose                        as
responsivity is calibrated against the working standards
of spectral responsivity. The filter radiometer response                                          ∂T    1        ∂f                (40)
                                                                                                     =−             ,
is a close approximation of the luminous efficacy                                                 ∂i    k        ∂T
function V(λ); it was measured at 5 nm intervals with
                                                                                                  ∂T    i         ∂f
4 nm resolution. Uncertainty for a V(λ) filter response                                              =− 2            ,             (41)
was propagated through the chain above. As there was                                              ∂k   k          ∂T
a significant time delay between establishment of the                      and
responsivity working standards and the calibration of
the filter radiometer, the long-term drift component [3]                                         ∂T            ∂f                  (42)
                                                                                                     = Ln (T )    ,
was added to its uncertainty, fully-correlated between                                           ∂Sn           ∂T
wavelengths.


                                                                     313


                                                      Volume 109, Number 3, May-June 2004
               Journal of Research of the National Institute of Standards and Technology


where                                                                              to 2400 nm, at an operating temperature of 2950 K.
                                                                                   This calculation assumes that the spectral emissivity of
                     ∂f         ∂ Ln (T )
                        = −∑ Sn           .                        (43)            the black-body, determined essentially in the visible
                     ∂T    n       ∂T                                              spectral range, is constant over the full spectral range.
                                                                                   The assumption is supported by spectral comparison of
Hence the uncertainty in temperature is given by                                   this variable-temperature black-body with a fixed-point
                                                                                   black-body [13]. All of these values are fully cor-
                 2
            ∂T  2         ∂T  2
                                     2
                                                                                   related, with a correlation coefficient of +1 independent
u 2 (T ) =      u ( i) +      u ( k)                                           of wavelength, as the radiance of a black-body in-
            ∂i            ∂k 
                       2
                                                                                   creases at all wavelengths as the temperature increases
             ∂T  2                    ∂T ∂T                                      and the temperature is the sole-influence parameter
        + ∑        u ( Sm ) + ∑ ∑             u( Sm , Sn )
          m  ∂S m             m n ≠ m ∂Sm ∂Sn
                                                                                   between wavelengths.
                                                         (44)
                                                                                   6.   Working Standards of Spectral
where u (Sm, Sn) is the covariance between Sm and Sn.                                   Irradiance
   The standard uncertainty in temperature for the
spectral measurement alone, propagated through the                                    Spectral irradiance working standards are FEL-type
calibration chain described above, is 0.052 K. With                                lamps, calibrated against the variable-temperature
substitution of the derivatives, the first two terms of                            black-body in the NIST FASCAL facility [12].
Eq. (44) can be written in terms of the relative uncer-                            Uncertainty components for this transfer have been list-
tainties in i and k as                                                             ed in detail in Ref. [12]. Table 5 lists the components,
                                                                                   whether they are correlated between wavelengths, the
                                  ∂ Ln (T )                                      relative standard uncertainty at a wavelength of 655 nm
u (T ) = ∑ Sn Ln ( T )    ∑S                  urel 2 ( i) + urel 2 ( k) .
                                      ∂T                                         and whether they are wavelength dependent. Wave-
                               n
         n                n
                                                                                   length uncertainty (assumed random, with a standard
                                                                   (45)            uncertainty of 0.05 nm in the set value) has two effects.
The multiplying factor in Eq. (45) has a value of 344 K                            The first is direct, in determining the value of the
for a V(λ) filter responsivity and a temperature of                                spectral irradiance at the desired setting. The second
2950 K, equivalent to an effective wavelength of                                   applies only to the relative shift in spectral irradiance
569 nm. The relative standard uncertainty for the i and                            between the black-body source at a temperature of
k terms combined is 0.019 %, leading to an uncertainty                             2950 K and that of the lamp, typically with a distribu-
in temperature of 0.065 K. The multiplying factor also                             tion temperature near 3200 K; this second effect is
applies to the estimated uncertainty of 0.0001 [13] in                             much reduced compared to the first. The black-body
the emissivity of the black-body, for which the temper-                            temporal stability component is correlated between
ature uncertainty is 0.034 K. Combining all these terms                            wavelengths because it represents a slow temperature
leads to a standard uncertainty in the temperature of the                          drift during measurements that are sequential with
blackbody of 0.090 K.                                                              wavelength; as a minor component, it is taken as fully
   The spectral irradiance of the blackbody at wave-                               correlated here. By contrast, the lamp current may
length λn is then given by                                                         fluctuate on a much shorter time scale and so its effect
                                                                                   is uncorrelated between wavelengths.
                     π rBB
                        2
                           π r 2 (1 + δ )                                             The lamp standards drift with use. This drift, gener-
          En =                            ε Ln ( T) .              (46)            ally inversely proportional to wavelength [14], is corre-
                            D2
                                                                                   lated between wavelengths and it is the dominant
                                                                                   uncertainty component. Figure 4 shows the relative
Given the relative standard uncertainties of 0.0001 in                             standard uncertainty for the spectral irradiance of the
emissivity, 0.05 % for the combined geometric terms                                working standards in the visible spectral range, with
for measurements with the Fully Automated Spectro-                                 and without the drift component included. Correlation
radiometric Calibrations facility (FASCAL) [12] and                                coefficients between spectral irradiance values in the
the uncertainty of 0.090 K in temperature, we can                                  visible spectral region range in value from 0.35 to 0.50.
calculate the uncertainty in spectral irradiance of the                            Adding in the long-term drift raises these values to the
black-body for the FASCAL spectral range of 250 nm                                 range 0.90 to 0.93.



                                                                             314


                                                    Volume 109, Number 3, May-June 2004
                  Journal of Research of the National Institute of Standards and Technology


Table 5. Uncertainty components (relative standard uncertainty) for         6.1   Interpolation of NIST Standards of Spectral
the working standards of spectral irradiance propagated from the                  Irradiance
black-body (BB)
                                                                               Most NIST calibrations of spectral irradiance are
  Component       Uncertainty at   Correlated between   Wavelength          provided at 26 discrete wavelengths in the range
                     655 nm           wavelengths?      dependent?          250 nm to 1600 nm [1]. Fig. 5 shows relative standard
                       (%)                                                  uncertainties and Fig. 6 shows the correlation coeffi-
  BB irradiance        0.055              Yes              Yes              cients for this range, calculated as in the previous
                                                                            section. NIST procedure is to interpolate these data
  BB spatial           0.05               Yes              No
                                                                            using a two-stage fit representing a black-body distri-
   uniformity
                                                                            bution modified by a degree-5 polynomial representing
  BB temporal          0.03               Yes              Yes              emissivity, preferably in two spectral ranges [1].
   stability                                                                Problems of fitting the data have been previously
                                                                            addressed [15]. An alternative method is to interpolate
  Wavelength           0.02               No               Yes
                                                                            directly, using for example a cubic-spline [8]. In either
   accuracy
   (0.05 nm)                                                                case, uncertainties should be propagated through the
                                                                            process used, including correlations between the
  Spectroradio-        0.05               No               No               measured values. Neither interpolation method will
   meter                                                                    provide accurate values in the region of known spectral
   stability
                                                                            absorption or emission lines.
  Transfer             0.05               No               No                  Figure 7 shows uncertainties propagated from
   stability                                        (below 2300 nm)         the lamp distribution given in Ref. [1] (with the
                                                                            value at 555 nm corrected to the true value of
  Lamp current         0.02               No               Yes              0.102 W ⋅ m-2 ⋅ nm-1) for both cases, using the uncer-
   stability
                                                                            tainties and correlations propagated as above. Only the
                                                                            upper spectral range of 350 nm to 1600 nm is consid-
                                                                            ered here. The cubic-spline interpolation reproduces
                                                                            the uncertainty at the input points. The higher-values of




Fig. 4. Relative standard uncertainty of the spectral irradiance            Fig. 5. Relative standard uncertainty of the spectral irradiance
working standards in the visible wavelength range, with and without         working standards over the 250 nm to 1600 nm wavelength range of
the long-term drift component.                                              a typical calibration.




                                                                      315


                                               Volume 109, Number 3, May-June 2004
              Journal of Research of the National Institute of Standards and Technology




              Fig.6. Correlation coefficients for the spectral irradiance working standards between wavelengths over the
              250 nm to 1600 nm wavelength range of a typical calibration.



uncertainty for the fitted values arise because the                   (including correlations) to those obtained by a cubic-
reduced value of chi-squared is ≈ 5. (The relatively                  spline method. The structure shown is an artifact
poor fit was masked in previous calculations by the                   typical of polynomial fitting. Spline interpolation
much larger uncertainty assigned to the black-body                    reproduces the input values, as shown in the figure.
temperature determination.) The uncertainty distribu-                 Fitting has the ability to smooth through random varia-
tion for both cases follows the expectation for a thermal             tions in the input data, provided the fit function has a
source. Figure 7 also shows the uncertainty distribution              good physical basis. It is recommended that cubic-
calculated from a conventional weighted fit that does                 spline interpolation be used to interpolate the cali-
not take into account the correlations between the input              brated spectral irradiance values to intermediate wave-
points. While the average value through the spectral                  lengths, with the caveat that regions of known line
range is similar to the fitting including correlations, the           features should be avoided.
distribution over wavelength is not one expected on                      Correlation coefficients for spline-interpolated
physical grounds, showing the importance of including                 values at different wavelengths in the important visible
the correlations.                                                     region are in the range 0.92 to 1.0, reflecting the high-
   The fitting process, particularly when made in two                 ly correlated input data. Given this fact, uncertainty
stages, has a low number of degrees of freedom, with                  estimates for combined spectral data may be made by
the attendant problems of high residuals near the end-                interpolating the data itself, interpolating the quoted
points of the range if checked against data on a finer                uncertainties and then assuming that the interpolated
spacing. The cubic-spline interpolation of smooth data                values are fully correlated. This method will remain
is not expected to show such structure. Figure 8 shows                valid while the long-term drift component dominates
the ratio of interpolated values obtained by fitting                  the uncertainty.


                                                                316


                                                     Volume 109, Number 3, May-June 2004
                 Journal of Research of the National Institute of Standards and Technology


                                                                               standard uncertainty in CCT is 0.9 K [16,17]; uncer-
                                                                               tainties in the intermediate (u,v) chromaticity values are
                                                                               (0.00004, 0.00001) with a correlation coefficient of 0.66
                                                                               between them. For this same source, the uncertainty in
                                                                               distribution temperature is 0.8 K [6]. Further uncertainty
                                                                               is added in the transfer process to the device under test.

                                                                               8.   Continuously-Tunable Laser Systems

                                                                                  Laser-based systems continuously tunable in wave-
                                                                               length over a wide spectral range are now being
                                                                               coupled to cryogenic radiometers [18]. Many more
                                                                               wavelengths than the fixed values used with HACR
                                                                               may be used to measure the quantum yield of the trans-
Figure 7. Relative standard uncertainty for interpolated values of             fer trap detectors. This is particularly useful in the
spectral irradiance of a calibrated lamp. Fitting is by the recommend-
ed NIST SP250-20 method, with correlations included and ignored.
                                                                               wavelength region below 400 nm, where reliable
                                                                               modeling of the quantum yield of a particular set of
                                                                               silicon photodiodes may be difficult [19, 20]. Residuals
7.    NIST Photometric Standards                                               in the fitting of a particular function can be large com-
                                                                               pared to the measurement uncertainty, and the silicon
   The results of Sec. 4 can be applied to the integrated                      properties used to model the surface reflectance loss
response of a photometer. For a true Illuminant A source,                      may not be reliable. In these regions, the new laser
a photometer whose V(λ) response was measured against                          systems allow measurements to be taken at closely
the NIST spectral responsivity working standards at                            spaced wavelengths so that reliable interpolation can
5 nm intervals will have a relative standard uncertainty                       be made without the need for a physical model. The
in response of 0.016 %. This is one required component                         spectral responsivity of a trap detector can be inter-
when determining the photometric units [2].                                    polated directly, varying the wavelength spacing of the
   Calibrations are also provided of correlated color                          data points to suit the rate of change in responsivity
temperature (CCT), by comparison with a lamp                                   with wavelength. The example in Sec. 6 shows that
calibrated against the NIST spectral irradiance                                uncertainty propagation through direct interpolation
standards at a wavelength interval of 5 nm. For an                             can lead to lower, more realistic uncertainties (but more
Illuminant A source, i.e. a CCT value of 2856 K, the                           strongly correlated) than those obtained by fitting.




                            Fig. 8. Ratio of values calculated by fitting to those by spline interpolation. The points
                            spline to input show the position of the input values.




                                                                         317


                                                   Volume 109, Number 3, May-June 2004
                Journal of Research of the National Institute of Standards and Technology

                                                                              [4] Guide to the expression of uncertainty of uncertainty in meas-
9.    Conclusion                                                                  urement, International Organization for Standardization,
                                                                                  Geneva (1993).
   Many of the national metrology institutes realizing                        [5] P. R. Bevington and D. K. Robinson, Data Reduction and Error
primary standards in spectral radiometry now trace                                Analysis for the Physical Sciences, 2nd Ed., McGraw Hill, MA
their reference to a cryogenic radiometer in a way                                (1992) p. 147.
                                                                              [6] W. Woeger, Uncertainties in models with more than one output
similar to that described here, at least for the visible                          quantity, CIE Proceedings of the CIE Expert Symposium 2001,
spectral range. Correlations between values at different                          CIE Vienna 2001 pp. 12-17.
wavelengths in the base data may be high. Proper                              [7] Ref. [5], p. 194.
understanding of the uncertainties in calibrated artifacts                    [8] J. L. Gardner, Uncertainties in interpolated spectral data, J. Res.
based on such standards then requires that these corre-                           Natl. Inst. Stand. Technol. 108 (1), 69-78 (2003).
                                                                              [9] T. R. Gentile, J. M. Houston, and C. L. Cromer, Realization of
lations be propagated through the calibration chain.                              a scale of absolute spectral response using the National Institute
Methods of realizing spectral irradiance may differ in                            of Standards and Technology high-accuracy cryogenic radio-
detail from those used at NIST, but fitting and inter-                            meter, Appl. Opt. 35, 4392-4403 (1996).
polation are common and the techniques described here                        [10] Silicon n, k values used here were those discussed in detail in
apply.                                                                            Ref. [9].
                                                                             [11] Ref. [3], p. 68.
   The examples here lead to generally lower uncertain-                      [12] H. W. Yoon and C. E. Gibson, Long-term temporal stability of
ties than previous estimates. Inter- and intra-laboratory                         the National Institute of Standards and Technology spectral
comparisons may then lead to results inconsistent with                            irradiance scale determined with absolute filter radiometers,
a given uncertainty analysis. Proper estimation of                                Appl. Opt. 41, 5872-5878 (2002).
uncertainties, rather than over-estimation, then leads to                    [13] H. W. Yoon, C. E. Gibson, and P. Y. Barnes, Realization of the
                                                                                  National Institute of Standards and Technology detector-based
the increased probability of detecting systematic effects                         spectral irradiance scale, Appl. Opt. 41, 5879-5890 (2002).
which may have been overlooked in the original analy-                        [14] R. D. Saunders and J. B. Shumaker, The 1973 NBS scale of
sis, which in turn leads to a better understanding of the                         spectral irradiance, NBS Tech. Note 594-13 (1973).
practice of spectral radiometry. Correlations in the                         [15] L. K. Huang, R. P. Cebula, and E. Hilsenrath, New procedure
spectral quantities between wavelengths are generally                             for interpolating NIST FEL lamp irradiances, Metrologia 35,
                                                                                  381-386 (1998).
partial and may be high; these must then be included                         [16] J. L. Gardner, Correlated colour temperature-uncertainty and
in the uncertainty analysis of subsequent radiometric                             estimation, Metrologia 37, 381-384 (2000).
calculations that combine the spectral quantities. One                       [17] J. Fontecha, J. Campos, A. Corrons, and A. Pons, An analyti-
clear outcome of the analysis is that both spectral                               cal method for estimating correlated colour temperature uncer-
irradiance values and their uncertainties provided by                             tainty, Metrologia 39, 531-536 (2002).
                                                                             [18] S. W. Brown, G. P. Eppeldauer, and K. R. Lykke, NIST facility
NIST at visible wavelengths can be simply interpolated                            for spectral irradiance and radiance responsivity calibrations
for subsequent measurements and uncertainty estima-                               with uniform sources, Metrologia 37, 579-582 (2000).
tion, with the interpolated values taken as fully                            [19] T. Kubarsepp, P. Karha, and E. Ikonen, Interpolation of the
correlated.                                                                       spectral responsivity of silicon photodetectors in the near ultra-
                                                                                  violet, Appl. Opt. 39, 9-15 (2000).
                                                                             [20] S. W. Brown, private communication.
Acknowlegments
   The author wishes to acknowledge the support of
NIST through its Guest Researcher program. T. R. Gentile,                    About the author: James L. Gardner is a research
T. C. Larason, and H. W. Yoon provided useful background                     fellow with the CSIRO National Measurement
information for this paper.                                                  Laboratory, Sydney, Australia and was a Guest
                                                                             Researcher at NIST. The National Institute of
                                                                             Standards and Technology is an agency of the
10.     References                                                           Technology Administration, U.S. Department of
 [1] J. H. Walker, R. D. Saunders, J. K. Jackson, and D. A.                  Commerce.
     McSparron, Spectral irradiance calibrations, Natl. Inst. Stand.
     Technol. Spec. Publ. SP250-20 (1987).
 [2] Y. Ohno, Photometric calibrations, Natl. Inst. Stand. Technol.
     Spec. Publ. SP250-37 (1997).
 [3] T. C. Larason, S. S. Bruce, and A. C. Parr, Spectroradiometric
     detector measurements, Natl. Inst. Stand. Technol. Spec. Publ.
     250-41 (1998).




                                                                       318



```



## Source: NBS Special Publication 250-20 Spectral Irradiance Calibrations

```text
  NBS Measurement Services:




                              Spectral

                              Irradiance

                              Calibrations



                                                             NBS
                                                             Special

                                                             Publication

                                                             250-20




Donald A. McSparron




                              U.S. Department of Commerce

                              National Bureau of Standards


                         Center for Radiation Research
The Center for Radiation Research is a major component of the National Measurement Laboratory in the National
Bureau of Standards.  The Center provides the Nation with standards and measurement services for ionizing
radiation and for ultraviolet, visible, and infrared radiation; coordinates and furnishes essential support
to the National Measurement Support Systemfor ionizing radiation; conducts research in radiation related
fields to develop improved radiation measurement methodology; and generates, compiles, and critically
evaluates data to meet major national needs. The Center consists of five Divisions and one Group.


Atomic and Plasma Radiation Division
Carries out basic theoretical and experimental research into the            • Atomic Spectroscopy
spectroscopic and radiative properties of atoms and highly ionized          • Atomic Radiation Data
species; develops well-defined atomic radiation sources as radiometric      • Plasma Radiation
or wavelength standards; develops new measurement techniques and
methods for spectral analysis and plasma properties; and collects,
compiles, and critically evaluates spectroscopic data.  The Division
consists of the following Groups:


Radiation Physics Division
Provides the central national basis for the measurement of far ultra-           Far UV Physics
violet, soft x-ray, and electron radiation; develops and disseminates           Electron Physics
radiation standards, measurement services, and data for for these radia-        Photon Physics
tions; conducts theoretical and experimental research with electron,
laser, ultraviolet, and soft x-ray radiation for measurement applica-
tions; determines fundamental mechanisms of electron and photon inter-
actions with matter; and develops advanced electron- and photon-based
measurement techiques.  The Division consists of the following Groups:


Radiometric Physics Division
Provides national measurement standards and support services for ultra-   • Spectral Radiometry
violet, visible, and infrared radiation; provides standards dissemination • Spectrophotometry
and measurement quality assurance services; conducts research in optical • Radiometric Measurement Services
radiation, pyrometry, photometry, and quantum radiometry; and develops
spectroradiometric and spectrophotometry standards and calibration
procedures. The Division consists of the following Groups:


Radiation Source and Instrumentation Division
Develops, operates, and improves major NBS radiation facilities             •   Accelerator Research
including the electron Linac and race track microtron; develops,            •   Linac Operations
designs, and builds electronic and mechanical instrumentation for           •   Electronic Instrumentation
radiation programs and facilities; provides national leadership             •   Mechanical Instrumentation
in the standardization of nuclear instrumentation; and develops
new competence in radiation sources and instrumentation.  The
Division consists of the following Groups:


Ionizing Radiation Division
Provides primary national standards, measurement services, and basic            Office of Radiation Measurement
data for applications of ionizing radiation; develops new methods of            Radiation Theory
chemical and physical dosimetry; conducts theoretical and experimental          Radiation Chemistry and Chemical
research on the fundamental physical and chemical interactions of                 Dosimetry
ionizing radiation with matter; provides essential standards and                Neutron Measurements and Research
measurement support services to the National Measurement Support                Neutron Dosimetry
System for Ionizing Radiation; and develops and operates radiation              Radioactivity
sources needed to provide primary radiation standards, fields, and              X-Ray Physics
well-characterized beams of radiation for research on radiation                 Dosimetry
interactions and for development of measurement methods. The Division
consists of the following Office and Groups:


Nuclear Physics Group
Engages in forefront research in nuclear and elementary particle physics;
performs highly accurate measurements and theoretical analyses which
probe the structure of nuclear matter; and improves the quantitative
understanding of physical processes that underlie measurement science.


NBS MEASUREMENT SERVICES:
SPECTRAL IRRADIANCE CALIBRATIONS


James H. Walker

Robert D. Saunders

John K. Jackson

Donald A. McSparron



Center for Radiation Research
National Measurement Laboratory
National Bureau of Standards
Gaithersburg, MD 20899




                   V'

 s                &
                   S3-


 ?1




U.S. DEPARTMENT OF COMMERCE, Clarence J. Brown, Acting Secretary
NATIONAL BUREAU OF STANDARDS, Ernest Ambler, Director
Issued September 1987


                    Library of Congress Catalog Card Number:             87-619862


                   National Bureau of Standards Special Publication 250-20
             Natl. Bur.   Stand. (U.S.), Spec. Publ. 250-20, 102 pages (Sept. 1987)
                                          CODEN: XNBSAV




  Commercial products- materials and instruments- are identified in this document for the sole pur-
  pose of adequately describing experimental or test procedures. In no event does such identification
  imply recommendation or endorsement by the National Bureau of Standards of a particular product;
  nor does it imply that a named material or instrument is necessarily the best available for the purpose
  it   serves.




                                 U.S. GOVERNMENT PRINTING OFFICE
                                          WASHINGTON: 1987

For sale by the Superintendent of Documents, U.S. Government Printing Office, Washington,   DC 20402-9325


                              PREFACE

The calibration and related measurement services of the National Bureau
of Standards are intended to assist the makers and users of precision
measuring instruments in achieving the highest possible levels of
accuracy, guality, and productivity.  NBS offers over 300 different
calibration, special test, and measurement assurance services.  These
services allow customers to directly link their measurement systems to
measurement systems and standards maintained by NBS.  These services
are offered to the public and private organizations alike.  They are
described in NBS Special Publication (SP) 250, NBS Calibration Services
Users Guide   .




The Users Guide is being supplemented by a number of special
publications (designated as the "SP 250 Series") that provide a
detailed description of the important features of specific NBS
calibration services.  These documents provide a description of the:
(1) specifications for the service; (2) design philosophy and theory;
(3) NBS measurement system; (4) NBS operational procedures; (5)
assessment of measurement uncertainty including random and systematic
errors and an error budget; and (6) internal quality control procedures
used by NBS.  These documents will present more detail than can be
given in an NBS calibration report, or than is generally allowed in
articles in scientific journals.   In the past NBS has published such
information in a variety of ways.   This series will help make this type
of information more readily available to the user.

This document (SP 250-20), NBS Measurement  Services:  Spectral
Irradiance Calibrations, by J. H. Walker, R. D. Saunders, J. K.
Jackson, and D. A. McSparron, is the twentieth to be published in this
new series of special publications.  It describes the calibration of
the spectral irradiance of tungsten quartz-halogen lamps over the
wavelength region of 250 to 2400 nm, and of uv-emitting deuterium lamps
over the range of 200 to 350 nm (see test numbers 39040C, 39050C, and
39070S in the SP 250 Users Guide).  Inquiries concerning the technical
content of this document or the specifications for these services
should be directed to the authors or one of the technical contacts
cited in SP 250.

The Center for Radiation Research (CRR) is in the process of publishing
21 documents in this SP 250 series, covering all of the calibration
services offered by CRR.  A complete listing of these documents can be
found inside the back cover.

NBS would welcome suggestions on how publications such as these might
be made more useful.  Suggestions are also welcome concerning the need
for new calibration services, special tests, and measurement assurance
programs


George A. Uriano                  Chris E. Kuyatt
Director                          Director
Measurement Services              Center for Radiation Research

                                  i i i


ABSTRACT:       This   paper     describes       the    measurement     methods       and     the
instrumentation used in the realization and transfer of the NBS                       scale of
spectral irradiance.     The basic measurement equation for                   the irradiance
realization is derived.         The spectral responsivity            function,       linearity
of response,   and "size of source"         effect of        the spectroradiometer are
described.     The   analysis    of    sources    of      error   and   the    estimates       of
uncertainty are described.            The   assigned uncertainties            (3cr   level)    in
spectral irradiance range         from 2.2% at 250 nm to 1.0% at 654.6 nm to
6.5% at 2400 nm.


Key Words:     blackbody;       calibrations;          radiometry;   response linearity;
slit- scattering function;      spectral irradiance;         standards.




                                            iv


                         TABLE OF CONTENTS



   I.   INTRODUCTION                                        1


  II.   SCALE DERIVATION AND TRANSFER                       2


 III.   MEASUREMENT APPARATUS                               8
        A.  Variable Temperature Blackbody                  9
        B.  Lamp Sources                                   11
            1.  Pyrometer Lamp                             11
            2.  Special Integrating Sphere Source          11
            3.  Spectral Irradiance Working Standards      13
            4.  Test Lamps                                 13
        C.  Spectroradiometer                              13
            1.  Fore-optics                                13
            2.  Monochromator                              16
            3.  Detectors                                  16
        D.  Control and Data Acquisition System            17

  IV.   MEASUREMENT OF INSTRUMENT AND SOURCE PARAMETERS    18
        A.  Spectral Responsivity Function                 18
        B.  Linearity of Response                          19
        C.  Size of Source                                 20
        D.  Polarization                                   21

   V.   PROCESS OF SPECTRAL IRRADIANCE REALIZATION         21

  VI.   PROCESS OF SPECTRAL IRRADIANCE TRANSFER            23

 VII.   SAFETY CONSIDERATIONS                              23

VIII.   SCALE REALIZATION DATA ANALYSIS                    24

  IX.   UNCERTAINTY ESTIMATION                             25
        A.  Integrating Sphere Source
              Spectral Radiance Uncertainty                26
        B.  Radiance to Irradiance Transfer Uncertainty    28
        C.  Test Lamp Irradiance Transfer Uncertainty      28
        D.  Overall Uncertainty of the
              Primary Working Standards                    29
        E.  Overall Uncertainty of a Group of Test Lamps   29

   X.   REFERENCES                                         31




                                        v


                         TABLE OF CONTENTS (continued)



APPENDIX A:   Report of Calibration and Type FEL Lamp Standards
                of Spectral Irradiance - 1986

APPENDIX B:   FASCAL Description in Optical Radiation News

APPENDIX C:   Detailed Procedures for
                Routine Spectral Irradiance Calibrations

APPENDIX D:   Data Reduction and Quality Control

APPENDIX E:   Deuterium Lamp Standards of Spectral Irradiance   -   1986

APPENDIX F:   Spectral Irradiance Deuterium Lamp Report
                                                        of Calibration




                                     vi


                            LIST OF FIGURES



FIGURE   1.   Spectral Radiance Measurement Setup                     4

FIGURE   2.   Spectral Irradiance Measurement Setup                   5


FIGURE   3.   Irradiance Calculation Geometry                         6


FIGURE   4.   Variable Temperature Blackbody Schematic               10

FIGURE   5.   Central Section of Variable Temperature Blackbody .... 12

FIGURE   6.   Mapping Profile of Integrating Sphere Aperture         14

FIGURE A-l.     Modified Type FEL                                   A-7

FIGURE C-l.     Modified Type FEL                                  C-16

FIGURE C-2.     FEL Modification                                   C-17

FIGURE C-3.     Kinematic Lamp Mount                               C-18

FIGURE C-4.     Alignment Jig                                      C-19

FIGURE E-l.     Deuterium Lamp Standard                             E-8

FIGURE E-2.     Electrical Circuit for Operating Deuterium Lamps.. E-9




                                       vii


                          LIST OF TABLES



TABLE   I.    Integrating Sphere Spectral Radiance Uncertainty
                (3a) in Percent                                    33

TABLE II.     Radiance to Irradiance Transfer Uncertainty
                (3a) in Percent                                    34

TABLE III.    Test Lamp Irradiance Transfer Uncertainty
                (3a) in Percent                                    35

TABLE IV.     1986 Spectral Irradiance Scale Uncertainty
                (3a) in Percent                                    36

TABLE V.      1986 Spectral Irradiance Scale Transfer
                Uncertainty (3a) in Percent                        37

TABLE D-l.    Measurement Design for Type FEL Spectral
                Irradiance Standards                              D-8

TABLE D-2A.   Standard Lamp Coefficients                          D-9

TABLE D-2B.   Position Coefficients                               D-9

TABLE D-3.    Standard Lamp Drift Rates                          D-10

TABLE E-l.    Deuterium Lamp Uncertainty Estimates (3a)           E-7




                                      viii


I.                                                     INTRODUCTION


         Spectral irradiance                      ,    denoted        Ex   ,     is    defined as the radiant flux of
wavelength                A   incident on a surface per unit wavelength interval and per
unit area on the surface. Mathematically




                                     EA    = d 2 <£/dA-dA                                                             (1)




where         d2   <f>
                           is the element of incident flux and                                 dA and dA are the elements

of wavelength and area respectively.


         The National Bureau of Standards                                      (NBS)    presently issues two types of
spectral irradiance standards. Type FEL (ANSI designation) lamps, modified
to   a    medium               bipost        base,            are    calibrated                as        standards       of       spectral
irradiance at 31 wavelengths over the spectral range 250 to 2400                                                                run.    These
lamp standards                  are designated in NBS                          Special Publication 250                      [1]    as    item
39040C        (former designation 7.5G)                             for 250 to 1600                 run.       For 250 to 2400 nm
the lamp standards are designated as item 39070S.                                                   Deuterium lamp standards
of spectral irradiance are calibrated at 16 wavelengths over the spectral
range 200 to 350 nm.                              These lamp standards are designated as item 39050C
(former designation 7.5J).


         In        1963,        the        National       Bureau       of       Standards           established             a     scale    of
spectral irradiance                         [2]       using a group of 200 W,                       quartz -halogen,              tungsten
coiled-coil                   filament           lamps.            Although           these     lamps          were      compact          and
relatively                 easy       to      use,       the        spectral           irradiance           below        400       nm     was
insufficient                   for        many        applications.             For     this        reason,        the          scale     was
transferred to a group                            of 1000 W, quartz -halogen lamps which increased the
spectral                 irradiance         by        about    a    factor       of     five.            The     uncertainties            (3a

level)         assigned               to     this       scale       were        about     3%        in     the    visible- infrared
spectral region and 8% in the ultraviolet spectral region.


         A widespread need for higher accuracy led NBS, in the early 1970' s, to
initiate development of an improved scale of spectral irradiance.                                                                  The new



                                                                       1


scale, with estimated uncertainties about 1/3                                           those of the earlier scale,
was      first        disseminated                in       1973       [3].      The          detailed           techniques       for
realizing this            scale      have       undergone             several       evolutionary changes                   in    the
past   decade.            This      report       is    a    description                 of    the        current process          of
realization          of     the     NBS        spectral      irradiance                 scale       and     of    the     current
procedures for the routine spectral irradiance calibrations.


       The      modified          type         FEL     quartz           halogen              lamps        are     issued        with
uncertainties (stated in percent), estimated at the 3a level, ranging from
2.2%     at       250       nm      to     1.0%       at    654.6        nm    to        6.5%       at    2400    nra.           The
uncertainties estimated for the deuterium lamps are 7.5% at 200 and 210 nm
and 5% for the spectral range 220 nm to 350 nm.                                               The deuterium lamps are
used mainly in the range 200 nm to 250 nm because of the increased flux
available       as    compared            to    the    modified              type       FEL        lamps.        The     spectral
irradiance values transferred to the deuterium lamps in the spectral range
200 to 250 nm are based on the hydrogen and blackbody line arcs developed
primarily for use in the vacuum ultraviolet                                   [4]   .        From 250 nm to 350 nm the
reported spectral irradiance values are transferred from the modified type
FEL    lamps.         The    equipment           used       for       the     deuterium             lamp    calibrations          is

identical to that used for the modified type FEL lamp calibrations, and the
measurement procedures are very similar.                                     The body of this report will be
limited to a description of the calibration of the modified type FEL lamps.
Details of the calibration of the deuterium lamps are given in Appendix E.
Appendix F is a sample report of calibration for the deuterium lamps.




II.                         SCALE DERIVATION AND TRANSFER


       The NBS scale of spectral irradiance is derived from the NBS scale of
spectral radiance             [5]    which is based on a realization of the International
Practical Temperature Scale (IPTS-68) starting with a gold point blackbody
[6].     The     average          spectral radiance over the exit aperture of a special
integrating sphere source is determined and then the flux from the sphere
source    which       enters        the        receiving          aperture          of       the    spectroradiometer             is

calculated. This technique is used to determine the spectral irradiance at
the detector receiving aperture and thus establishes a spectral irradiance




                                                                  2


scale.    As    a matter               of convenience the scale is transferred to a group of
four,     1000       W,       quartz -halogen                         lamp     primary                working            standards         using   an
averaging sphere -monochromator combination designed for spectral irradiance
measurements.             These        lamps are used to maintain the NBS scale of spectral
irradiance.           The lamps are recalibrated every 50 to 100 burning hours.


        Figure    1       shows the setup used to measure the spectral radiance of the
special     integrating                 sphere              source.                Figure                 2    shows       the    setup     used    to

transfer       the        spectral        irradiance                       scale        to        a           group      of      primary    working
standards


        The geometry used for the spectral irradiance determination is shown
in    Figure     3.            The      following method                           is       used to                 determine       the    spectral
irradiance at the receiving aperture of the spectroradiometer produced by
the     integrating            sphere         source                         The    spectral                       irradiance,               at    the
receiving aperture due to the spectral radiance, L A                                                                 ,   at any point on the
source aperture is



                              EA =       LA   •   dco                                                                              (2)




where u> is the solid angle defined by the receiving aperture and a point on
the source aperture. To calculate the flux at the receiving aperture due to
the entire        source aperture,                          it        is     necessary to integrate over the entire
projected area of the source aperture



                                                  LA    •   du>   •
                                                                      dA                                                           (3)




where dA=dx- dy cos0      •
                                   .     L A is a function of                           6   ,   <f>   ,
                                                                                                              x,   and y      so that




                              *A
                                   =              LA ($       ,<f>    ,x,y) cos0
                                                                              •         •
                                                                                            do>- dx- dy                            (4)




where
               is the angle between the normal to the surfaces of the apertures

               and a line connecting a single point on each                                                              aperture




                                                                              3


    Z3

    CD
    00

    C
    CD

    E
    Z5
    0)
    o
    CD



    CD
    O
    c
    X5
    O
    cr



    o
    CD

    00




    UJ
    cr
    ZD
    O


4


5


    Ll_




6


         4>    is the azimuthal angle

         x is the horizontal location of a point on the source aperture

         y is the vertical location of a point on the source aperture


Assuming that the source is Lambertian and nearly uniform, L A (0,0,x,y) can
be replaced by an average radiance L A                                      to give



                                                        cos# -dwdx-dy                                         (5)




where
         dco       = cos0/r 2 -dx' -dy'
         x' ,y'              is a point on the receiving aperture

          r is the                slant distance from x' ,y' to x,y


This gives



              *a    = La                         cos 2 6 /r 2 dx
                                                               •
                                                                    '
                                                                        •   dy   '   •   dx dy
                                                                                           •                  (6)
                                           ^RA


where
         ASA is the area of the source aperture
         ARA is the area of the receiving aperture


For     circular,                 coaxial        source       and           receiving            apertures,   this   integral
evaluates to



  $ A = LA     •    tt
                         2
                             /2   •
                                      R2    -    (R A   -   4-r x 2 -r^) 1 ' 2                                (7)




where
          R2 = d 2 + r x z + r 2 2
          d is the normal distance between source and
               receiving apertures
          rx       is the radius of the source aperture

          r2       is the radius of the receiving aperture




                                                                        7


A more convenient expression is

                                                       1   +   5   + 2-8 z + 5-S 3 +             (8)



where     8       = (r 1 2 -r 2 2 )/R 4    .     Finally,


                                                           1   +   S   +                        (8A)



        The last step is to compare the spectroradiometer outputs produced by
the integrating sphere source and each working standard.


        Once the primary working standards have been calibrated, they are used
to measure            the spectral             irradiance of test lamps.            Modified type FEL test
lamps are calibrated in groups of twelve and details of their calibration
are covered in Appendix C.




III.                                    MEASUREMENT APPARATUS


        Spectral           radiance and spectral irradiance calibrations                         are performed
on     the        NBS     Facility             for    Automated            Spectroradiometric        Calibrations
(FASCAL)      .     Appendix B is a concise description of this facility.                                       Block
diagrams          of the measurement                 apparatus are shown in Figures              1    and   2   .   The
principal components are:
                     A.    Variable Temperature Blackbody
                     B.    Sources
                           1   .   Pyrometer Lamp
                           2.      Special Integrating Sphere Source
                           3.      Spectral Irradiance Primary Working Standards
                           4.      Test Lamps
                     C.    Spectroradiometer
                            1.     Fore-optics
                                   a.     Averaging Sphere
                                   b.     Mirrors and Entrance Slit Masks
                           2   .   Monochromator
                            3.     Detectors
                     D.    Control and Data Acquisition System



                                                                   8


A.   Variable -Temperature Blackbody


       The variable- temperature blackbody                            is      used over a temperature range
from about 800 °C to about 2400 °C.


       A schematic cross-section of the variable- temperature blackbody                                                    is

shown in Figure            4.    The blackbody cavity is located in the central portion
of a high density graphite tube,                          which is resistively heated in an argon
atmosphere.          Electric current                is   supplied to             the        graphite tube       through
water-cooled electrical connections at each                                      end of the tube. The tube is
surrounded by a double-walled graphite radiation shield, with carbon black
fill    between the walls.                   This     assembly           is      surrounded by a water-cooled
metal     housing,         with     an       observation            port      which      can    be     sealed     during
evacuation            of the     atmosphere within                   the housing prior to flushing with
argon.          A    window        is    provided         at       the     top    of    the    housing    for    visual
pyrometer           observation of            the     temperatures               along the      tube    interior.            A
second window at the rear of                         the housing allows radiation from the rear
wall of the graphite tube to fall on a silicon photodiode. The photodiode
provides a signal for automatic                           control          of      the saturable-reactor power

supply        for    the   tube.         A germanium photodiode,                       whose    response         extends
further        into     the      infrared      region,               replaces          the     silicon    cell             for
operation at temperatures below 1000                           °C.       The blackbody          mounting        provides
adjustment           in two angular and three trans lational                                 degrees     of     freedom,
allowing        for precise positioning and radiometric scanning over the                                         target
area and the beam solid angle.


        The     graphite        tube    is    about 200 mm               long,     with an inner         diameter of
about 11 mm. The outer surface is tapered to improve temperature uniformity
along its length.               The wall is about 4 mm thick at mid- length where a                                    2   mm
diameter hole in the wall allows for observation of the emitted flux. The
tube     is    partitioned into              small    cylindrical              sections by a series of thin
graphite disks             separated by thin graphite cylinders located at                                    intervals
along         the bore.         Holes in the graphite disks permit                            measurement        of        the

temperatures in the middle and upper sections with a visual pyrometer.                                                     The

holes     vary in diameter from 6 mm for the uppermost disk to 0.75 mm for the
disk     below the central section.                       The central             cylindrical        section,         which




                                                               9


                      PYROMETER




FIGURE   4.   Variable Temperature Blackbody Schematic

                            10


provides the observed flux,                            is      9    mm high and 10 mm in diameter. The inside
wall is threaded                      to reduce        its partial reflectivity                             [7,8].          Figure      5    shows
a cross-sectional view of the central section.



              The      blackbody         emissivity                has been assessed by                      measurements                   of the
solid              angle subtended by the cavity opening,                                       the partial reflectivity of
the graphite material                         [7],     the         temperature gradients,                         and the absorption
by gases               [8].    The     solid angle subtended at the rear wall of the cavity by
the       inner          edge    of     the     observation hole                  is       about          0.03        sr.    The       measured
partial                reflectivity           of      the          graphite       is        0.02          sr" 1   .         The        measured
temperature gradient over                              the         length of the viewing cavity is less than
1    K.           Experimental investigations of possible                                       absorption              of radiation by
gases              has     disclosed           only        weak             absorption lines at 589 and 589.6                                   run

(Na)          and        at     766.5         nm (K)       .         The resulting estimate of emissivity is
0.9990 + 0.0005                  .




B.        Lamp Sources


          1   .    Pyrometer Lamp.                    This          lamp    is    used as a secondary standard for
realizing                the    spectral           radiance          scale.            It       is    a    highly           stable          vacuum
tungsten- strip                 lamp     which        is       operated at             a    single         current           to    produce       a

spectral radiance of about eight times that of a gold point blackbody at
654.6 nm (about 1530 K radiance temperature).                                                   The lamp drift rate is less
than 0.02% per 100 hours when operated at a single current level                                                                   .




          2.        Special          Integrating           Sphere      Source.                       This     source              has         been
specially constructed to be unpolarized and to have high output in the IR
part              of     its    spectrum.              It          consists       of        a    heat-sinked,                 water-cooled
integrating sphere with a 1000 W quartz -halogen,                                                     modified type FEL lamp
mounted next to the entrance port.                                          The    integrating sphere                        is    5.0 cm       in

diameter with a 23 mm diameter entrance port and a 20 mm diameter exit port
located about                   100°     from        the       entrance         port.           The       inside        sphere         wall     is

coated with pressed high purity polytetraf luoroethylene (PTFE)                                                               [16]      to give

high reflectivity in the IR. A modified type FEL lamp is mounted with its
envelope               about    3     mm from the entrance port of the sphere and located so
that it does not directly irradiate the inside wall of the sphere opposite




                                                                           11


                         ]    r




FIGURE   5.   Central Section of Variable
               Temperature Blackbody

                         12


the exit port.                           The sphere          itself is made of copper and is mounted in a
heat-sinking copper plate.                                    Copper          tubing is              soldered to the sphere and
plate and the entire assembly is water-cooled to prevent the                                                                source from
overheating.                       A precision circular aperture whose area has been accurately
measured is attached at the exit port.


            Because                of        the    multiple           reflections              in     the    integrating          sphere,
entering radiation is randomized, producing a uniform, depolarized radiant
flux        at          the       exit port.               The    uniformity              is    verified when the exit port
aperture                is    mapped during the irradiance realization procedure                                                 (Figure    6

shows           a       typical mapping profile)                        .      Depolarization was                 tested at        650     ran

using an unpolarized source and a linear polarizer and found to be complete
within the measurement precision of 0.1% (3a level).


        3.              Spectral              Irradiance          Primary          Working           Standards.            Four    1000     W
quartz -halogen,                        modified type FEL lamps were selected as primary working
standards.                        This       type    lamp has          a     clear bulb              and a    tungsten coiled-coil
filament                 (CC-8)          and       has   a   rated           life    of        500    hours    at    120    V.      Before
calibration,                      the        lamp base       is    converted to a medium bipost base and the
base        structure                   is    encapsulated in an epoxy-ceramic compound.                                         The posts
that            form         the        bipost       base        are        6.35    mm     (1/4        in)    diameter      cylindrical
stainless steel rods that extend 20.64 mm (13/16 in) from the bottom of the
epoxy-ceramic                      block.            The     posts           are    spaced           22.23   mm     (7/8   in)     between
centers.                      A    metal           plate     bearing           the       lamp        identification         number       and
indicating the electrical polarity is attached to the rear surface                                                                   (side
away from the spectroradiometer ) of the epoxy-ceramic block.


        4.          Test Lamps.                     The test lamps are also modified type FEL lamps.


C   .   Spectroradiometer


        1   .       Fore-optics


                    a.       Averaging Sphere.                         The averaging sphere is 2.5 cm in diameter
with a              1    cm 2       area precision circular entrance port and a                                        3   x 12 mm exit

port located about 100° from the                                        entrance port.                 The inside sphere wall is




                                                                              13


                                                        0.22     0.30    0.31


                                0.28    0.28    0.23    0.21     0.28    0.31        0.30    0.31   0.44


                        0.45    0.25    0.14    0.13    0.15     0.21    0.28        0.36    0.43   0.48   0.46


                0.42    0.21    0.08    0.03    0.06    0.09     0.15    0.20        0.31    0.42   0.48   0.53   0.61


        -0.10   0.25    0.06    -0.04   -0.04   0.03    0.12     0.16    0.18        0.24    0.37   0.43   0.55   0.67   0.75


        0.32    0.11    -0.05   -0.11   -0.07   0.04    0.11     0.13    0.14        0.21    0.31   0.40   0.53   0.67   0.79


-0.44   0.21    0.00    -0.15   -0.18   -0.13   -0.02   0.05     0.10    0.11        0.15    0.22   0.33   0.49   0.66   0.80   0.86


0.46    0.15    -0.07   -0.21   -0.22   -0.14   -0.05   -0.01     0.06   0.08        0.13    0.18   0.25   0.42   0.61   0.80   0.88


0.40    0.11    -0.12   -0.28   -0.26   -0.21   -0.14   -0.08     OJX)   0.05        0.08    0.13   0.24   0.38   0.60   0.84   0.95


0.43    0.14    -0.11   -0.28   -0.29   -0.24   -0.18   -0.12    -0.05   0.00        0.06    0.14   0.26   0.44   0.67   0.93   1.08


-0.21    0.15   -0.10   -0.32   -0.34   -0.31   -0.25   -0.19    -0.14   -0.10       0.00    0.12   0.28   0.46   0.68   0.94   1.09


         0.12   -0.13   -0.36   -0.42   -0.41   -0.35   -0.30    -0.22   -0.16       -0.01   0.15   0.30   0.47   0.67   0.93


         0.07   -0.12   -0.34   -0.43   -0.43   -0.37   -0.33    -0.27   -0.20       -0.02   0.15   0.32   0.50   0.69   0.90


                -0.14   -0.35   -0.45   -0.47   -0.42   -0.37    -0.30   -0.20       -0.03   0.16   0.36   0.52   0.68


                        -0.29   -0.40   -0.44   -0.40   -0.34    -0.27   -0.16       0.00    0.17   0.35   0.50


                                -0.41   -0.41   -0.38   -0.29    -0.21   -0.10       0.05    0.23   0.29


                                                        -0.27    -0.19   -0.08




                         Values are      %   difference from central value



                                                        Wavelength       -   654.6 nm

                                                        Target Area = 0.6 mm wide by 0.8 mm high

                                                        X Increment = 1.06 mm

                                                        Y Increment = 1 06 mm    .




                                                                Overall Mapping Correction = + 0.14%




          FIGURE        6.       Mapping Profile of Integrating Sphere Aperture



                                                                    14


coated with                pressed high purity                 PTFE.       This    material            has    been       found      to

fluoresce             at       certain wavelengths under certain conditions                                   [17],      but when
the        sources              being      compared        have        approximately                the       same        spectral
distribution,                  fluorescence is not a problem.                       The radiation entering the
sphere is randomized by multiple reflections in the sphere,                                                   thus producing
uniform,          depolarized radiant flux at the exit port.                                           This uniformity was
verified              to       within     the     measurement          precision             of    0.1%       (3a       level)     by
radiometrically scanning the exit port of the sphere.                                                   Depolarization was
tested at              500      nm      and 650 nm using an unpolarized source                                  and a         linear
polarizer and found to be complete within the measurement precision of 0.1%
(3ct   level)


           The difference                 in the      solid angle of irradiation for the irradiance
lamp        and        the       integrating          sphere    source        is     only          a     problem         when      the
reflectance of the averaging sphere wall is not uniform. This high purity,
3     mm    thick          PTFE      sphere        coating     provides           this       uniformity,            and    it      was
verified by determining the spectral irradiance of a lamp mirror- system                                                           [3]

whose solid angle could be varied.                                   Negligible difference (<0.1%)                            in the
results was                observed over the range of solid angles viewed (the conical
full angle was varied from 1.85° to 10°).


              b   .    Mirrors and Entrance Slit Masks.                             In the radiance measurement
mode, the radiance source is imaged with unit magnification onto a polished
stainless steel mask placed directly in front of the entrance slit of the
monochromator              .      In the        irradiance measurement mode,                       the    exit port of the
averaging              sphere        is     imaged      with    unit        magnification                onto       a    different
polished              stainless         steel      mask.       The     mask determines                  the   height          of   the

system field stop (source target area) and the entrance slit determines the
width.        In the radiance mode the stop dimensions are 0.6 mm wide by 0.8 mm
high.            Also,          in this mode the optic axis lies within 1.5° of the axis of
the spherical mirror to minimize aberrations                                       [9]   .        In the irradiance mode
the    stop dimensions are approximately                               2   mm wide by 10 mm high.                          In this
mode       the        off -axis      angle       is    slightly larger,            but in this                case      the     image
quality is less important because of the homogeneity of the flux exiting
the averaging sphere




                                                                  15


       2.     Monochromator              A prism-grating double monochroraator is employed
to minimize         spectral scattering and to avoid multiple orders.                           It is used

over    the      wavelength range of 200 to 2400 nm.                     The dispersion varies with
wavelength from about             1   to 4 nm/mm.      The entrance aperture (solid angle) is
rectangular in           shape,       with a vertical angle of 7° and a horizontal angle
of 3.5°.         The wavelength setting is              calibrated against Hg and Th spectral
line standards (discharge lamps).                    The lines used are:

                  Hg Lines                                   Th Lines

                 1529. 58 nm                                 2400. 80 nm
                 1013. 97                                    2351. 47
                  576. 96                                    2063. 44
                  546. ,06                                   1730. 77
                  435. .84                                   1351. ,81
                  404 .66                                    1220. 69
                  365 .02                                     904, ,82
                  334 .15                                     800 ,00
                  312 .57                                     700, .08
                  302 .15                                     654 .57
                  296 .73                                     600 .71
                  275 .28
                  253 .65

The wavelength calibration is repeatable to within 0.05 nm.                                 The entrance,
intermediate, and exit slits are adjustable together as a unit from 0.01 to
3.0 mm, resulting in a nearly triangular -shaped spectral bandpass.


       3.    Detectors             Two    interchangeable detectors are used to cover the
wavelength range of the spectroradiometer                     .   For the 200 to 850 nm range, an
end-on        11-stage      photomultiplier          with    quartz      window     and   S-20     spectral
response is placed             behind the exit slit.              The detector is cooled to 258 K
with         a   thermoelectric          cooler.      The     anode       current    is     amplified and
converted to a 0 to 10 V signal                    by a programmable         DC amplifier. To ensure
linearity of response, the high voltage applied to the detector is normally
selected to restrict the detector current to 500 nA or less.


        A lead sulfide detector, cooled to 240 K by a thermoelectric cooler,
is   used for the 800 to 2400 nm range.                       The detector        and     the     exit slit
are placed at            the      foci     of      an ellipsoidal mirror,           which       images   the

exit        slit upon       the       detector      with     a demagnif ication of about 7.              The
detector output is amplified and converted to a 0 to                          1   V signal by a phase-




                                                        16


sensitive lock- in voltmeter, which is keyed to a 78 Hz sector disk placed
just before the plane                   mirror in the radiance mode or just after the exit
port of the averaging sphere in the irradiance mode.


         The signal from either detector-amplifier                                combination             is     fed to       a

5 1/2      digit voltmeter, capable of integration times ranging from one second
to several minutes.                   To facilitate alignment of optics or sources,                                    a HeNe

laser           is    placed     at     the   detector position,                      so    that    its beam           passes
through          the monochromator and fore-optics in the reverse direction.


D   .   Control and Data Acquisition System


         After initial alignment,                    the       FASCAL system               permits control of the
entire measurement process                        from        a remote         operator        console.          Component
positions,             instrument      settings,              sequence           of    operations,              and        data
collection              are     effected      by    either          stored       computer       programs,         operator
commands, or a combination of the two.


          The          system    is    directed          by    a    microcomputer            equipped          with    a    CRT
terminal and keyboard and a high-speed disk system for program and data
storage.             A modular     interface        controller            [10]    provides          the   link between
instruments              and computer.             All        measurement             signals       are        multiplexed
into          the       digital voltmeter                through         the    interface          scanner,           and the
instruments are remotely programmed                                and     controlled              through       interface
modules.               All     instrument settings                 and    signal           outputs are printed and
stored          on     disk     for    later analysis.


          The spectroradiometer (fore-optics,                            monochromator, and detectors),                       a

closed-circuit                TV camera,      and a photoelectric pyrometer are mounted on                                    a

carriage.              The      carriage can be moved by remote command along a linear
track,           to position the         spectroradiometer in front of any of the sources
mounted              at fixed stations along the track.                        The average move time between
stations is a few seconds,                        and positions are repeatable to about 0.1 mm.
The      TV      camera presents              a    highly magnified image of the monochromator
entrance slit                mask to video displays                 at    the spectroradiometer and at the

operator             console     for initial source alignment and subsequent monitoring.




                                                               17


The     pyrometer          is         used       for         the     initial             setting             of    the     variable
temperature              blackbody          to       its approximate temperature.




IV.            MEASUREMENT OF INSTRUMENT AND SOURCE PARAMETERS


        A.     Spectral Responsivity Function


        The relative spectral responsivity function of the spectroradiometer
is    determined            by         an        indirect method                 [11].         In     this        method,             the
relative responsivity function is treated as the product of two terms,                                                                the
responsivity              factor        and           the     slit-scattering                  function,              where           the
responsivity factor                   depends          only upon the wavelength of the observed flux
and     the     slit-scattering function depends only upon the difference between
the wavelength setting                      of       the     monochromator               and     the     wavelength of the
flux. This factorization of the spectral                                    responsivity function is valid if
the     instrument dispersion,                          aberrations,         scattering,              and diffraction are
constant over the wavelength region of interest.                                           This assumption is                    valid
in the central portion of the relative responsivity function,                                                        but       values
for           the        distant        wings are subject to error due primarily to                                         changes
in scattering and dispersion.


        The     responsivity                 factor          is     obtained         by        spectrally            scanning           a

continuous source                    standard          of     spectral       radiance using narrow                        (0.1        mm)
slits.         To    determine the slit-scattering function,                                        an integrating sphere
irradiated           by         a     high-powered                laser     is     spectrally             scanned          by         the
spectroradiometer,                    with the slit widths set at the 0.6 mm width used in
the     scale       realization              and transfer.                 The      plot            of the        output signal
versus wavelength is the                             mirror image of the plot of the slit-scattering
function versus                 wavelength.                 For a    647         nm Kr     laser,            the     function is
nearly triangular in shape with a width at half-height of 2.5 nm.                                                          Relative
to the peak value,                     the measured values                   decrease to about                    10" 3   at     3    nm,
10" A   at 15 nm,           and 10" 7 at 70 nm from                        the central wavelength.                        At 150 nm
from the central                    wavelength,             the value       decreases            to    10" 8      in the       short-
wavelength           wing           and to 10" 9            in     the long-wavelength                  wing.        Scans           with
488     nm    (Ar)   ,    514 nm        (Ar)     ,     and         676 nm    (Kr)         yield         similar            results.




                                                                    18


These values were confirmed                                    over        the central           and     near wing portions of
the   function by measurements                                      with         the direct method,             using a dye laser
tuned through a series of wavelengths with the spectroradiometer set at a
fixed wavelength [12].


        The measurement at                             647     ran   yielded the slit-scattering function used
for 654.6              ran,        where           the       spectral            distribution           mismatch of a variable
temperature blackbody                              and a        gold point blackbody                    requires         an    accurate
determination                  of           the       relative        responsivity                   function.         However,        the
measurements                  in       the        visible        cannot          be        applied    with    confidence        to     the
short -wave length region,                               since the dispersion varies by                            about       a factor

of 2.5          .      For this region,                      the central portion and near wings of the slit-

scattering                function                 are         determined              by scans         of     a   spectral           line
discharge               source,              and       values         in the distant              long-wavelength             wing     are
deduced                from        a        measurement              of     the            integrated        spectrally-scattered
radiation. With the wavelength set at a selected value in the 200 to 250                                                                ran

region,             the       signal from a calibrated lamp (radiance temperature 2475 K at
654.6           ran)    is recorded.                   A glass filter which blocks all radiation                                in     the
vicinity of the wavelength setting and passes about 90% of the radiation at
longer wavelengths is inserted into the beam. The ratio of signals with and
without             filter             is        taken       as the fractional                  contribution        of     spectrally
scattered radiation to the signal.                                          A second (identical) filter                   is added to

insure              that only scattered light is being observed in the                                             filtered          beam.
Results              with filters of different cutoff wavelengths (Corning filters                                                      CS

0-56 and CS 0-52) both indicate an integrated scattered light                                                            contribution
of less than 0.2% at 225                                ran.     The slit scattering function calculated from
this result and the known source distributions and responsivity factor are
less than               10" 9          at         wavelengths greater than                       200    ran     from     the    central
wavelength, in good agreement with the values measured in the visible.


        B   .        Linearity of Response


        The               degree             of       linearity            of        the     spectroradiometer           response       is

determined with                             an    automated beam                  conjoiner          [13,14].      A beam from a
constant                  source                 is    split              into         two      branches        whose      fluxes      are
independently                      attenuated                  or    blocked                 before          recombination           and




                                                                                19


further             attenuation.                    The         flux from both branches measured together
should equal to the sum of the                                  fluxes        from each          branch          when measured
separately (additivity)                    .        The       device        provides 96 levels of flux ranging
over a factor of about 500.                                The levels         are presented in random order to

avoid systematic errors and are interspersed with 29 zero flux levels.                                                                  A
microcomputer              controls the                    attenuating             filters and records the filter
positions            and       radiometer signals.                     The     data        is        least-squares               fitted
to       a       polynomial       response function to                        determine a correction factor by
which         the    radiometer        output                signal         must      be    multiplied                to    obtain       a

quantity            proportional               to     radiant flux.


         The        response      function of the spectroradiometer is dependent upon the
detector-amplifier employed.                              With the           photomultiplier                tube           in     place
(spectral range 200 to 850                          run) ,      the instrument response at all wavelengths

is linear to within                   0.2% for a range of anode currents from                                     1    to       500 nA.
Linearity measurements were performed at 900,                                          600,          300,    and 250 nm.               For
currents            much       less    than           1   nA,        the     signal        is    limited by noise.                     For
currents greater than                  1       mA the correction increases rapidly,                                   rising to 3%
at   7       mA.      The anode current                         is   restricted to less than 500 nA during
measurements              by   selection              of      appropriate          photomultiplier               tube       voltage.
Correction           factors      for           the       amplifier         ranges         are       determined             from       the
measurement of a known electrical current and combined with the                                                             linearity
correction factor.


         Linearity tests of two                              PbS      detectors       resulted              in        a correction

factor            which    is a linear                    function of the            signal          over        the range         1    to

280 mV.           The correction varies from 0.1% at                            3    mV to about 9% at 300 mV.                          To
avoid relying              on large corrections, sources are typically operated at near
equality in the PbS spectral region.


         C   .     Size of Source


         The         "size       of    source"               effect        (signal    contribution due                      to     flux
which            originates       outside                 the      target    area     and       is     scattered            into       the
measured beam by the fore-optics) is determined by observing the change in
signal from a 0.6 by                  0.8 mm area of a uniform diffuse source while placing




                                                                      20


various size masks                on     the    diffuse             source.          The     masks expose               source
areas           which     closely       approximate              the        radiant    areas      of     the    lamp,      the
blackbody and the integrating sphere source used in the scale realization.
As a check,         the effect is also evaluated by observing changes in the near-
zero signal from a "black hole" (an absorbing cavity                                         slightly          larger than
the 0.6 by 0.8 mm field stop)                       as     the       various surrounding area masks are
positioned.         The observed differences are used to apply                                      a     correction to
the   signals observed in                source           comparisons.                The effect is measured at
wavelengths         of    654.6    and    350       nm,    and values            for       other wavelengths               are
estimated from the assumption of                          an        inverse       wavelength dependence.                   The
correction varies from 0.04% to 0.1% at 654.6 nm depending upon the elapsed
time since the last mirror recoating.


        D   .    Polarization


        The polarization properties of the spectroradiometer and the sources
do not play a significant role                       in the spectral irradiance realization and
will not be discussed here.                    A discussion of polarization properties can be
found in reference [5].




V.                PROCESS OF SPECTRAL IRRADIANCE REALIZATION


        The      spectral    radiance          of    the       special         integrating          sphere      source      is

determined so that it can be used as a transfer standard for determining
spectral irradiance.              The spectral radiance output from the center point of
the integrating sphere aperture is compared to the spectral radiance output
from a variable temperature blackbody.                               The temperature of the blackbody is
determined         by     comparing      it     at        654.6        nm       to    a    high     stability           vacuum
pyrometer          lamp     calibrated          for        a      single        temperature             (about 1530 K)       .




The spectral radiance of the integrating sphere source                                            is     determined         at

31      different         wavelengths           from 250               to    2400 nm.        The        aperture     of    the

integrating         sphere    is       mapped       at     2000,        1050,        654.6    and       300    nm   and    its

average spectral radiance is computed for each wavelength.                                               Figure     6    shows
a typical mapping profile of the                          integrating sphere aperture.                         The mapping
correction varied less than 0.1% over the range of wavelengths measured.




                                                               21


          The     spectroradiometer is changed from the spectral radiance mode to
the      spectral          irradiance             mode        (see    Figures          1    and     2)    and     the    spectral
irradiances from the NBS primary working standards                                                 (PWS)       are compared to
the       spectral          irradiance             from         the        integrating            sphere        source     (ISS)
Appropriate partitions and baffles are erected to reduce scattered light to
less      than 0.1%.              The comparisons are done at the same                                    31    wavelengths at
which the integrating sphere source was calibrated for spectral radiance.
Two separate determinations are performed on each primary working standard.
The spectral irradiance of a primary working standard is determined using
the relationship




              E A (PWS)    = LA   •    (TT-r^/R 2         •   S PWS /S ISS                                       (9)




where           S pws /S ISS          is   the ratio of the                 irradiance signal from the primary
working          standard         to       the    irradiance           signal          from       the    integrating       sphere
source. The first part                       of    the expression comes from                            Equation (8A)       where
S    «   2-10" 16      .




          The     absolute            output      from the           integrating sphere source is monitored
at       six         wavelengths            (2000,       1600,       1050,      800,       600,   and 400       run)   during the
30       to     40     operating           hours     necessary             to    calibrate          the        primary    working
standards.            Finally,         the blackbody is used again to perform an abbreviated
spectral             radiance         calibration of the                   integrating sphere source.                    Spectral
radiance             drift corrections,              linear with time,                     for    the    integrating sphere
source can then be made if necessary.


          The measurement of the spectral radiance or spectral irradiance at a
single wavelength takes from about four to eight                                                   minutes, so it is only
necessary for our detectors to have good short term stability.




                                                                      22


VI.                PROCESS OF SPECTRAL IRRADIANCE TRANSFER


       The four modified FEL primary working standards are used to perform
spectral irradiance calibrations on test lamps                           .     A lamp screening process
is    used to select test lamps suitable for calibration. Lamps are annealed
and then are checked for stability, emission lines or absorption bands, and
for variations in goniometric output.                       For a selected group of twelve test
lamps,    each lamp is measured four times,                      once in each of the four source
positions and once against each of the four primary working standards. The
screening of lamps can take several weeks and the calibration procedure for
twelve test        lamps      takes    from two to three weeks.                     Details of the routine
spectral irradiance calibrations can be found in Appendix                                 C.




VII.                              SAFETY CONSIDERATIONS


        The main hazards in the FASCAL laboratory are due to radiation from
HeNe     lasers,    high        intensity      lamps,       deuterium         lamps,    and mercury       lamps.
Laser     signs    are       posted     to    alert     personnel       of      possible       hazards.    Light
baffles     are     in       place    when     high     intensity            sources    are    operating        and
absorbing glasses are used when viewing sources directly.                                       Warning signs
are    posted when deuterium                 lamps    are     operating and light baffles                 are    in
place.      The mercury          lamps       are   shielded to protect personnel from                           UV
radiation.         In addition,         protective glasses are worn by personnel when in
the vicinity of deuterium and mercury lamps.


        There     are    also    electrical hazards             due   to       lamp    and blackbody power
supplies     and        to   high     voltage      power      supplies        for     detectors.      Approved
grounded cables are used on all electrical equipment.




                                                         23


VIII.                         SCALE REALIZATION DATA ANALYSIS


        The spectral              irradiance scale is generally realized at the following
31 wavelengths:

                         250      run                            600 run
                         260                                     654.6
                         1 1 f\                                  -jr\r\
                         270                                     700
                         280                                     800
                         290                                     900

                         300                                    1050
                         310                                    1150
                         1 O f\
                         320                                    1200
                         330                                    1300
                         340                                    1540

                         350                                    1600
                         400                                    1700
                         450                                    2000
                         500                                    2100
                            555                                 2300

                                                                2400

Certain wavelength regions in the IR are skipped (around 1400                                     run   and 1800
to 1980     run)       in order to avoid atmospheric absorption bands.


        Since      the       total        operating    time    for    each   primary working            standard
during a complete scale realization is relatively short                              (8 to 12      hours)    ,   no
effort is made to account for irradiance lamp drift.                               The final assignment
of spectral irradiance is simply attributed to the lamp as of the midpoint
of   the    burning time.                 Between scale       realizations when the         group       of   four
primary         working           standards    is     being    used    as    a   basis    for     calibrating
additional lamps,                 their drifts are taken into account.                   Various empirical
drift models have been used [3].                       The present drift equation is


           EA      =    A     +     B-t                                                    (10)



where
            t is        time in burning hours
            A and B are constants determined by fitting
The fitting is performed independently at each wavelength.



                                                          24


              Drift of the                spectral         radiance                    of       the     integrating sphere               source     is

taken               into    account        by       simple          linear                 interpolation           in        time    between       the
initial and final spectral radiance values.


              An interpolation equation was developed for calculating the spectral
irradiance                  of     tungsten             halogen                 lamps           at      wavelengths           between       the     31

calibrated wavelengths.                             This equation is




                                                                n
        EA         = (A 0 + A 1     A     + ... + A„       •        )       •       A" 5    •   exp(a + b/A)            .      (11)




Setting the polynomial equal to                                     1,          multiplying both sides by                       A5   ,   and taking
                                                                                5
the log of both sides gives ln(E A                                      •           )=a+b/A       ,    in which it will be recognized
that exp(a) is an effective gray-body emissivity and                                                              b         is closely      related
to the reciprocal of the distribution temperature.                                                              A least squares fitting
using a weighting of                           1    is    performed to determine a and b.                                           With a and b
thus           fixed,           Equation        (11)      is        least              squares          fitted using a weighting of
1/E A 2            (assuming constant percentage measurement error) to determine A 0                                                           ,
                                                                                                                                                   A:   ,




.   .   .    Ajj   .   In practice it has been found that the final fit is considerably
improved if the spectrum is broken into two spectral regions, 250 to 400 run
and 350 to 1600                    run,    for separate fitting. See reference [3] for examples of
fitting Equation                        (11)       to    lamp       data.                  This method           is     only valid for the
continuous                  spectrum        and         does    not                 predict           emission     lines        and      absorption
bands.                 Spectral irradiance values predicted using Equation                                                           (11)   have an
uncertainty of about 0.5%.




IX.                                         UNCERTAINTY ESTIMATION


              The spectral irradiance scale uncertainty analysis is broken down into
three              parts.           First,          the    uncertainty                          in     the    spectral        radiance      of     the

integrating sphere source is determined.                                                              Second,    the        uncertainty in the
transfer                   to     the      spectral             irradiance                       primary         working            standards       is

determined.                      Third,        the       uncertainty                       in     the        transfer        from     the   primary




                                                                                     25


working standards to the irradiance test lamps is determined.                                                       The overall
uncertainty in the primary working standards is determined by combining in
quadrature the first and second parts.                                            The overall uncertainty in a group
of test                 lamps      is   determined by combining in quadrature all three parts.
All uncertainties are estimated at the 3a level.


          A.            Integrating Sphere Source Spectral Radiance Uncertainty


          The           uncertainties               in    the    spectral           radiance values             assigned to     the
integrating sphere source are obtained from the observed precision of the
measurements and the estimated systematic error in both the measured and
the provided quantities (e.g.,                                  temperature of melting gold). Uncertainties
obtained from the observed precision and from the published values of the
physical constants are based upon three standard deviations. Uncertainties
of       systematic                errors   are          estimated at             the    equivalent        of    three   standard
deviations


          In order                 to   examine          the    contributions            of   the various         errors to the
uncertainty in the spectral radiance of the integrating sphere source,                                                           an
approximate                      equation for the complete measurement process was derived by
using the Wien approximation to                                     the     Planck relation.               The details of the
derivation are described in reference [5],                                              The resulting equation is




l aH s a    "
                €
                    b
                        -
                            d MA
                             '
                                    Cl /[7r-A
                                                5
                                                    -(eV       W   Au )]        s r -fr -Mr /e,
                                                                                                  A r /A
                                                                                                             (12)




where,          with             VTBB    denoting          the     variable           temperature      blackbody         and   GPBB
denoting the gold point blackbody, the definitions of the quantities are:


MA   ,
         signal ratio of the VTBB- integrating sphere source comparison
Mr   ,
          signal ratio of the GPBB-VTBB comparison
sA   ,    size-of -source correction for the VTBB- integrating sphere source
         comparison
eB   ,   effective emissivity of the VTBB
d,       correction for integrating sphere source drift during calibration



                                                                           26


sr   ,       size-of -source correction for the GPBB-VTBB comparison
fr   ,
             linearity- range factor correction
T Au     ,    IPTS-68 temperature of melting gold
c1   ,       first radiation constant
c2   ,       second radiation constant
A,       wavelength of the VTBB- integrating sphere source comparison
Ar   ,
             wavelength of the GPBB-VTBB comparison, 654.6 nm


              Spectral          radiance uncertainties                    due       to     the   factors of Equation                (12)

are obtained from the partial derivative with respect to those factors and
the           estimated           uncertainty            in    the        factor.           Differences          between          errors
calculated                 by     Equation        (12)     and      those           calculated       by     the      exact        Planck
relation               are      negligible.          Note      that           for    the    wavelengths          1    and    lr     this
process            yields         the      error     due      to    inserting              the    wrong wavelength            in     the
spectral radiance calculation, not the error due to an incorrect wavelength
setting


              In addition to the factors which appear explicitly in Equation (12),
uncertainties in the ratios M x and M r arise from errors in the wavelength
settings A                 (0.1      nm)   and A r       (0.05 nm)        ,    in the current measurements of the
vacuum pyrometer lamps                           (0.2    mA)       and         the    integrating sphere source                     lamp
(0.3             mA)   ,   and       in    the     measured           spectral              responsivity          function.          The
uncertainties in the ratios due to wavelength setting and electric current
are          assessed at a number of wavelengths by measurement of the change in
signal ratio when varying these quantities.                                              The technique for determining
the effect upon the signal ratios due to the uncertainties in the measured
spectral responsivity function is derived in reference                                                    [18].       The spectral
radiance uncertainties due to these factors are then deduced from the ratio
uncertainties                   as    before.      The        signal          ratio,       lamp    current        and wavelength
setting errors are considered random; the remaining errors are systematic.


              Table        I     lists      the      uncertainties                  obtained       by     this       process.        The
calculated uncertainties,                            in percent               of    spectral       radiance,         are    tabulated
for          a    number        of wavelengths             over      the           calibration range.             The      individual
values are combined in quadrature to yield                                            the        combined    uncertainty             for




                                                                         27


each wavelength. These uncertainties apply to the spectral radiances values
of the integrating sphere source.


           B   .           Radiance to Irradiance Transfer Uncertainty


           The uncertainty in the transfer from the integrating sphere source to

the        spectral                              irradiance            primary        working       standards     is   obtained        from
examining                        the              contributions            of        the    various     errors    in   the     following
measurement equation,



         E A (PWS) = m-d 1 -f-(S PWS /S ISS )-L A (ISS)                                                                (13)



where
E x (PWS)              ,
                            spectral irradiance of a primary working standard
m,       mapping correction for the average spectral radiance of the integrating
         sphere source
dx   ,
          integrating sphere source drift correction
f,       linearity-range factor correction
S PWS /S ISS                 ,
                                 signal ratio of the primary working standard- integrating sphere
                                 source comparison
LA (ISS), spectral radiance of the integrating sphere source
                                         2
(n r x 2 )
     •                 •
                           (7r • r
                                     2       )   /R 2   ,
                                                             geometric factor in the irradiance calculation (see
                                                             Equations    7,    8,    and 9)


In        addition                       to         the        factors    which        appear       explicitly    in   Equation        (13),
uncertainties in the ratio                                              S PWS /S ISS       arise    from errors   in the wavelength
settings and in the electrical current measurements of the sources.                                                                    There
are        also                  uncertainties                     due     to        spectral      scattering,    stray       light,     and
averaging                        sphere                     responsivity   .         All    these     uncertainties       have         been
evaluated                        and              are         listed     in Table II.


           C       .        Test Lamp Irradiance Transfer Uncertainty


           The uncertainty in the transfer from the spectral irradiance primary
working                      standards to                       a group of irradiance test lamps                  is    obtained        from




                                                                                       28


examining                the       contributions              of        the    various      errors     in     the     following
measurement equation,


                E A (TL) = f-(S TL /S PWS )-E A (PWS)                                                        (14)



where
E A (TL)    ,
                    spectral irradiance of a test lamp
f,   linearity-range factor correction
S TL /S PWS         ,
                        signalratioof thetest lamp-primaryworking standard comparison
E A (PWS)       ,
                        spectral irradiance of a primary working standard


In   addition                 to       the    factors        which        appear       explicitly      in    Equation        (14),
uncertainties                     in   the        ratio    S TL /S PWS        arise    from errors     in    the wavelength
settings and in the electrical                                    current measurements of the sources.                         All
these uncertainties have been evaluated and are listed in Table III.


        D   .           Overall Uncertainty of the Primary Working Standards


        Table                IV    lists          the     overall        uncertainties        of     the    primary      working
standards.                   It is made up by combining the results of Tables                                 I    and II.     The
differences between lines la and lb (and between Ilia and Illb) are caused
by the systematic uncertainty introduced by an assumed uncertainty of 0.4 K
in the gold point temperature.


        E   .           Overall Uncertainty of a Group of Test Lamps


        Table V lists the overall uncertainties of a group of test lamps.                                                       It

is made up by combining                              the results of Tables I,                II,     and III and adding a
model           error.             The       model      error      is    necessary because           the    primary working
standards drift with time.                                 A time drift model is applied for each of the
primary working standards [see Equation (10)] but the possibility that this
drift may be wrong introduces an additional uncertainty in Table V, but not
included                in    Table          II    or     Table     IV.         This    uncertainty was             obtained by
comparing                the       calculated             extrapolated           spectral    irradiance           with   further
scale realizations.                           When the primary working standards                       are        used   between




                                                                          29


scale   realizations,       this   additional     uncertainty   must   be    combined    in
quadrature with the other uncertainties.


  The   differences between lines         la and lb   (and between IVa and IVb)         are
again   caused   by   the    systematic    uncertainty    introduced    by    an   assumed
uncertainty of 0.4 K in the gold point temperature.




                                             30


                                     REFERENCES




Uriano, G.A., Garner, E.L., Kirby, R.K. and Reed, W.P., eds                               .
                                                                                              ,   NBS
Calibration Services Users Guide 1986-88.                      Nat.   Bur.       Stand.       (U.S.),
Special Publication 250,               (July,   1986).


Stair, R.   ,
                 Schneider, W.E.,             and Jackson, J.K.,        A New Standard of
Spectral Irradiance,               Appl. Opt.    2,    1151-1154      (1963).


Saunders, R.D.                and Shumaker, J.B., The 1973 NBS Scale of Spectral
Irradiance, Nat. Bur.                Stand.   (U.S.)     Tech Note      594-13 (Apr.              1977).


Klose, J.Z. and Bridges, J.M., NBS Measurement Services:                              Radiometric
Standards in the Vacuum Ultraviolet, NBS Special Publication                                       250-3.



Walker, J.H.,             Saunders, R.D.        and    Hattenburg, A.T., NBS Measurement
Services:        Spectral Radiance Calibrations,                NBS     Special          Publication
250-1.


Waters, W.R.      ,
                          Walker, J.H.,       and     Hattenburg, A.T.,           NBS Measurement
Services:       Radiance Temperature Calibrations,                    NBS Special Publication
250-7.


De Vos,     J.C., Evaluation of the Quality of a Blackbody, Physica 20:
669-689 (1954).


Kostkowski ,H. J      .   ,
                               Erminy, D.E., and       Hattenburg, A.T.      ,
                                                                                  High        Accuracy
Spectral        Radiance          Calibration       of Tungsten-Strip        Lamps, Advances in
Geophysics, Vol.14. New York, NY, Academic Press Inc., 111-127 (1970).


Wilkinson, F.J.,                Astigmatism     Errors    in   Radiance          Measurements,
Metrologia 20, 11-18 (1984).




                                                 31


[10]   Popenoe, C.H.        and Campbell, M.S.,                       MIDAS Modular Interactive Data
       Acquisition System          -    Description and Specification, Nat. Bur. Stand.
       (U.S.)      Tech. Note 790,         (August,              1973).



[11]   Kostkowski, H.J.,           The     Relative               Spectral              Responsivity             and
       Slit-Scattering Function of a Spectroradiometer                                     ,
                                                                                                Chapter      7       of
       Self- Study Manual on Optical Radiation Measurements: Part                                                I    --

       Concepts, Natl. Bur. Stand. Tech. Note 910-4, 2-34,                                            (June,         1979).



[12]   Saunders, R.D.        and Shumaker      ,
                                                    J.B.,               Apparatus              Function          of        a

       Prism-Grating Double Monochromator                         .    (submitted to Applied Optics).


[13]   Saunders, R.D.        and        Shumaker, J.B.,                  Automated              Radiometric
       Linearity       Tester,         Appl. Opt. 23, 3504-3506 (1984).


[14]   Coslovi, L.        and      Righini, F.          ,        Fast        Determination              of       the
       Nonlinearity of Photodetectors                   ,
                                                            Appl. Opt.              19,    3200-3203 (1980).


[15]   The International Practical Temperature Scale of 1968, Metrologia
       5(2)   ,   35-44 (April,        1969)



[16]   Weidner, V.R.        and        Hsia, J.J., Reflection Properties of Pressed
       Polytetraf luoroethylene Powder,                     J.        Opt.    Soc   .    Am.,    71    (July,         1981).



[17]   Saunders, R.D. and Ott, W.R.             ,
                                                            Spectral Irradiance Measurements:
       Effect of UV Produced Fluorescence in Integrating Spheres, Appl. Opt.
       15,    827 (April,    1976).



[18]   Kostkowski, H.J. and Nicodemus, F.E.,                                 An     Introduction             to           the
       Measurement Equation, Chapter                    5    of Self- Study Manual on                        Optical
       Radiation Measurements: Part                 I       --    Concepts, Nat. Bur. Stand.                              (U.S.)
       Tech. Note 910-2,          58-92 (February,                    1978).




                                                            32


                                                  TABLE     I


            INTEGRATING SPHERE SOURCE SPECTRAL RADIANCE UNCERTAINTY (3a)
                                       IN PERCENT


                                                         Wavelength (nm)
          Source
             of
           Error              250      350     654.6        900         1300     1600     2000     2400

TAu       (S)                1. 29    0. 92     0. 49      0. 36        0. 25    0. 20    0. 16    0. 13
M r (r)                     0. 16     0. 11     0. 08      0. 20        0. 17    0. 12    0. 09    0. 36
M A (r)                     0. 25     0. 18     0. 08      0. 20        0. 22    0. 33    0. 66    1. 08
sr  (s)                     0. 26     0. 19     0. 10      0. 07        0. 05    0. 04    0. 03    0. 03
s x (s)                      0. 10    0. 10     0. 10      0. 10        0. 10    0. 10    0. 10    0. 10
f r (s)                      0. 26    0. 19     0. 10      0. 07        0. 05    0. 04    0, 03    0. 03
d (s)                        0, 10    0. 10     0. ,10     0, 10        0. 10    0. 10    0. 10    0. 10
e
    B    ( s )               0. 16    0. 09     0, .00     0. ,03       0. 05    0. 06    0, .07   0. 07
Ar setting (r)               0. .15   0. 08     0, .04     0, ,02       0. ,01   0. .00   0 ,01    0..01
A setting (r)                0 .03    0. .04    0 .03      0 .01        0. ,02   0, ,01   0 .01    0.,01
c1       (s)                 0 .00    0, .00    0 .00      0 .00        0, .00   0, .00   0 .00    0, ,00
c2       (s)                 0 .13    0, ,10    0 .05      0 .04        0 ,03    0, .02   0 .02    0 ,01
Lamp currents
  Quinn-Lee (r)              0 .11    0, .08    0 .04      0 .03        0 .02    0 .02    0 .01    0 .01
  1530 K (r)                 0 .05    0, .04    0 .02      0 .02        0 .01    0 .01    0 .01    0 .01
        ISS (r)              0 .08    0, .06    0 .03      0 .02        0 .02    0 .01    0 .01    0 .01
Spect Resp (s)               0 .08    0 .06     0 .03      0 .02        0 .02    0 .02    0 .01    0 .01




QUADRATURE SUM               1 .41    1 .01     0 .55      0 .49         0 .41   0 .44    0 .70    1   .   16



QUADRATURE SUM               0 .58    0 .42     0 .25      0 .34         0 .33   0 .39    0 .69    1   .   15
   WITHOUT TAu




                 Notes:   Random errors denoted by           (r)    ,
                                                                        systematic errors by (s)

                          Sources of error described on page 26




                                                    33


                                       TABLE II

            RADIANCE TO IRRADIANCE TRANSFER UNCERTAINTY (3a)
                               IN PERCENT


                                                  Wavelength (nm)
     Source
       of
     Error            250     350       654.6        900         1300    1600     2000    2400

Spws/^iss   (r)     0. 42    0. 08       0. 06      0. 84        0. 86   1. 46    2. 60   5. 73
f (s)               0 26     0 19        0 10       o 07         0 05    0 04     0 03    0 03
m (s)               0. 10    0, 10       0. 10      0. 10        0. 10   0. 10    0. 10   0. 10
dj (s)              0. 10    0. 10       0. 10      0. 10        0. 10   0. 10    0. 10   0. 10
A (r)               0. 02    0. 02       0. 02      0. 02        0. 02   0. 02    0. 02   0. 02
Lamp currents
   ISS (r)          0. 08    0, 06       0. 03      0. 02        0. 02   0, ,01   0. 01   0. 01
   PWS (r)          0, ,08   0. 06       0. 03      0. ,02       0. 02   0. 01    0, 01   0. 01
Geom Factor (s)     u zu
                      .
                             n
                             u zu
                               ,
                                 OH.     u on
                                           ZU
                                           ,        u on
                                                    n            A
                                                                 u on
                                                                   zu
                                                                   ,     u on
                                                                           zu
                                                                           ,      u zu
                                                                                   ,
                                                                                            or>
                                                                                          u zu
                                                                                            ,




Spec Scat (s)       0 ,05    0, .05      0. .05     0 .05        0 .05   0 .05    0 ,05   0. 05
Stray Light (s)     0 ,02    0 .02       0 ,02      0 .02        0 ,02   0 .02    0 ,02   0, ,02
Av Sph Resp (s)     0 ,01    0, .01      0 .01      0 .01        0 ,01   0 .01    0 ,01   0, ,01




SYSTEMATIC ERR.     0 .36    0 .31       0 .27      0 .26        0 .26   0 .25    0 .25   0 .25



RANDOM ERR.          0 .43   0 .11       0 .08      0 .84        0 .86   1 .46    2 .60   5 .73




QUADRATURE SUM       0 .57   0 .33       0 .28      0 .88        0 .90   1 .48    2 .61   5 .74




         Notes:   Random errors denoted by            (r)    ,
                                                                 systematic errors by (s)

                  Sources of error described on page 28




                                               34


                                        TABLE III

                    TEST LAMP IRRADIANCE TRANSFER UNCERTAINTY (3a)
                                      IN PERCENT


                                                Wavelength      (nra)
     Source
        of
      Error                250    350   654.6       900       1300      1600   2000   2400

S TL /S PWS   (r)         0.87   0.21    0.15     0.42        0.68      0.72   1.59   2.60
f (s)                     0.01   0.01    0.01     0.01        0.01      0.01   0.01   0.01
Lamp Currents
   PWS (r)                0.08   0.06    0.03     0.02        0.02      0.01   0.01   0.01
   TL (r)                 0.08   0.06    0.03     0.02        0.02      0.01   0.01   0.01




SYSTEMATIC ERR.           0.01   0.01    0.01     0.01        0.01      0.01   0.01   0.01


RANDOM ERR.               0.88   0.22    0.16     0.42        0.68      0.72   1.59   2.60




QUADRATURE SUM            0.88   0.22    0.16     0.42        0.68      0.72   1.59   2.60




          Notes:       Random errors denoted by (r)       ,
                                                              systematic errors by (s)

                       Sources of error described on page 29




                                            35


                                               TABLE IV

                            1986 SPECTRAL IRRADIANCE SCALE UNCERTAINTY (3a)
                                              IN PERCENT

                                    (derived from Tables    I   and II)




                                                    250     350    654.6    900   1300   1600   2000   2400
                                                     nmnmnmnmrmrmnmnm
  I.   NBS SPECTRAL RADIANCE SCALE

       a.   Absolute error (with                   1.41    1.01    0.55    0.49   0.41   0.44   0.70   1.16
            respect to SI units)

       b.   NBS long term reproducibility          0.58    0.42    0.25    0.34   0.33   0.39   0.69   1.15
            (without TAu see Table I)
                        ,




 II.   RADIANCE TO IRRADIANCE TRANSFER

       a.   Systematic errors                      0.36    0.31    0.27    0.26   0.26   0.25   0.25   0.25


       b.   Random errors (3a precision)           0.43    0.11    0.08    0.84   0.86   1.46   2.60   5.73




III.   SPECTRAL IRRADIANCE SCALE UNCERTAINTY
              (Quadrature Sum)

       a.   With respect to SI units               1.52    1.06    0.62    1.01   0.99   1.55   2.71   5.85



       b.   NBS long term reproducibility          0.81    0.53    0.38    0.94   0.96   1.53   2.70   5.85




                                              36


                                                      TABLE V

                         1986 SPECTRAL IRRADIANCE SCALE TRANSFER UNCERTAINTY               (3ct)
                                                IN PERCENT

                                     (derived from Tables       I,    II and III)




                                                         250         350   654.6    900   1300     1600   2000   2400
                                                          nmnmnmnmnmnmnmnrn
  I.    NBS SPECTRAL RADIANCE SCALE

        a.      Absolute error (with                    1.41     1.01      0.55    0.49   0.41     0.44   0.70   1.16
                respect to SI units)

        b.      NBS long term reproducibility           0.58     0.42      0.25    0.34   0.33     0.39   0.69   1.15




 II.    RADIANCE TO IRRADIANCE TRANSFER

        a.       Systematic errors                      0.36     0.31      0.27    0.26   0.26     0.25   0.25   0.25


        b.      Random errors (3a precision)            0.43     0.11      0.08    0.84   0.86     1.46   2.60   5.73



        c   .   Model error                             1.38     0.80      0.78    0.77   0.77     0.82   1.00   1.20




III. TEST LAMP IRRADIANCE TRANSFER

       a.       Systematic errors                       0.01     0.01      0.01    0.01   0.01     0.01   0.01   0.01



        b.      Random errors (3a precision)            0.88     0.22      0.16    0.42   0.68     0.72   1.59   2.60



IV.     UNCERTAINTY OF REPORTED VALUES
               (Quadrature Sum)

        a.      With respect to SI units                2.23     1.35      1.01    1.34   1.42     1.89   3.29   6.51



        b.      NBS long term reproducibility           1.83     0.99      0.88    1.29   1.40     1.88   3.29   6.51




                                                 37




APPENDIX A
REPORT OF CALIBRATION AND
TYPE FEL LAMP STANDARDS OF

SPECTRAL IRRADIANCE   -   198 6




                   TABLE OF CONTENTS   -   APPENDIX A


1.   Report of Calibration                                         A-l

2.   Type FEL Lamp Standards of Spectral Irradiance     -   1986   A-4




(mv. u-m)

                             U.S. DEPARTMENT OF COMMERCE
                               NATIONAL BUREAU OF STANDARDS

                                 Gaithersburg, MD 20899



                             REPORT OF CALIBRATION
                                     of
                      One Standard of Spectral Irradiance
                              (250 nm to 1600 nm)
                                 Supplied to:


        (See your Purchase Order No.                          dated

1 .    Material

     One 1000-watt,  quartz-halogen, modified type FEL, tungsten
coiled-coil filament lamp has been supplied by the National
Bureau of Standards as a standard of spectral irradiance and
bears the designation F-000.

2 .     Calibration

      The lamp was calibrated using the equipment and procedures
described in NBS Special Publication 250-20, "Spectral Irradiance
Calibrations at NBS", Walker, J.H.      Saunders,, R.D.,  Jackson,
J.K.,   and McSparron, D.A.   (1987), a copy of which is enclosed.
                                     ,

The preparation and operation of the modified type FEL lamp
supplied for this calibration are described in the enclosure,
"Type FEL Lamp Standards of Spectral Irradiance - 1986".      Note
particularly paragraph IV of this enclosure which describes the
orientation of the test lamp.

3 .     Results

     The results of this test are given in the attached Table 1.
The uncertainties of the reported values at the 3cr level are
summarized in Table 2.      Details on the estimation of these
uncertainties are given in SP 250-20.


Prepared by:                                   Approved by:


John K. Jackson                                Donald A. McSparron
Radiometric Physics Division                   Radiometric Physics Division
Center for Radiation Research                  Center for Radiation Research


NBS Test No.      :   534/
Date:                                                                 Page   1   of   3


REPORT OF CALIBRATION




                                 TABLE       1



     Spectral irradiance (W/cm    at 50.0 cm from Lamp F-000 when
                                         )

operated   on   dc with the polarity as indicated        on   the
identification plate attached to the lamp base.


                   Wavelength                    Lamp No. F-000
                     (   nm)                        7.900 A

                         250                         0. 160
                         260                         0 . 280
                         270                         0.480
                         280                         0.770
                         290                         1. 160

                         300                         1. 690
                         310                         2.380
                         320                         3.280
                         330                         4.410
                         340                         5.770

                         350                         7.400
                         400                         20.20
                         450                         41.00
                         500                         68.20
                         555                         107   .   0

                         600                         129.0
                         654.6                       158. 0
                         700                         179.0
                         800                         208. 0
                         900                         217 0 .




                     1050                            208.0
                     1150                            192 0 .

                     1200                            183 0 .

                     1300                            164. 0
                     1540                            122 0 .


                     1600                            114 0 .




NBS Test No.   :   534/
Date:                                                              Page   2   of   3



                                 A-2


D Z
  Do
t>
rt   co
(6
••   H
     (D
     10
     a
          Z                       5*    CO                      CO      Z      m     >
     z    DO                            ^<        o      o»             DO     <b    a*
     o    CO     rt
                 CT
                                  §
                                  a
                                        (0
                                        rt
                                                  a
                                                  a>
                                                         3
                                                         a
                                                                to
                                                                rt
                                                                        CO     (0
                                                                               •O
                                                                                     (A
                                                                                     o
          o      n      ^>        o
                                  B
                                        (t>

                                        B
                                                         o
                                                         B
                                                                a>
                                                                B       o
                                                                               (B
                                                                               o
          3      (D     c z             to                      P>      3      rt
     Ul   0Q     (n               (D    rt        H      (t>    rt      0q
     co
          ri-
                 •O
                 (t>
                        a hS      fl
                                  ft
                                                  n
                                                  o      H              rt
                                                                               rt
                                                                               O
          ot     o      (o o      O               H      O              (6           ft
                 rt     rt   Tj   •-t                    n                     CO    l-t

                                  W                      V)     in             M O
                 rt          JO                                 •t                   ft
                 O      ©    PI         o                         O     n
          (D                      co    H                to       t-t   (0
                 CO
                 M
                        co   o    q     V)               Q        la    T3     f**   £
          H                                                             ft     rt    h-
          o             §    H    •a
                                  ti
                                                         •a
                                                         t-t
                                                                        o      »     rt
          g*
                 %           O    (D
                                  O
                                                         a
                                                         o              o
                 rt
                 (0
                             <
                             1
                             PI
          rt                 CO                                         rt




           l-1    ro              o      o        M      o        o      o           I-*       to
                                                                                               Ul
           00
           u>
                  to
                  co
                                  00
                                  00
                                         o    1
                                                  CO
                                                  00     co
                                                                  CO
                                                                  OS
                                                                         Ul
                                                                         00
                                                                                               o
                                         t-




           o      f-*              o     o        o       o       o      o                     co
           VO
           VO
                  co               to
                                   ro
                                         o
                                         I-   1
                                                  00
                                                  o       1-1
                                                                  co
                                                                  *->    to
                                                                                      ©
                                                                                      t-   1
                                                                                               Ul
                                                                                               O

           O                       o     o         o      o        o     o            o        OS
           CO
           00
                  o                os
                                         o
                                         f-»              o        to    to           Ul
                                                                                               Ui
                                                                                               4>
                                                   00     00       *J    Ul           Ul
                                                                                               OS


           f->    I-1              o     o         o      o        o     o            o        VO     n
           to
           NO
                  CO
                  •F-              to
                                         ©
                                         f-1
                                                          00       to
                                                                   Os
                                                                         CO
                                                                         •p-          VO
                                                                                               O
                                                                                               O      pi
                                                                                                      co
                                                                                                      n H
                                                                                                      > go
                                                                                                      pi
                                   o     o         ©      o        o     o            o        co

           O      to
                                   as
                                   00
                                         ©                00
                                                          OS
                                                                   to
                                                                   Os
                                                                         CO
                                                                         CO           M        O
                                                                                               O
                                                                                                      CO
                                                                                                      *3


           I-1    f-1              o     o         o               o     o            o        OS
           00
           00
                  00
                  VO               to
                                         o         00
                                                   to     OA
                                                                   to
                                                                   Ul
                                                                         CO
                                                                         VO
                                                                                      '.p*

                                                                                      p*
                                                                                               O
                                                                                               O
                                                                                                      9
           CO     co                     o         t-1    to       o     o            o        to
                                                                                               o      z
           to
           VO
                  to
                  VO
                                   Ul
                                   VO
                                         o
                                         t-"
                                                   ©
                                                   o
                                                          Os
                                                          o
                                                                   to
                                                                   Ul
                                                                         Os
                                                                         VO           o        o
                                                                                               o
                                                                                                      CO

           Os     Os               to    O         I-1    Ul       o     f-»          h-1      to
                                                                                               .o
           Ul     Ul               Os
                                   o     ©
                                         f-   1
                                                   to
                                                   o      CO
                                                                   to
                                                                   Ul
                                                                         I-*
                                                                         Ul
                                                                                      I-1
                                                                                      Os
                                                                                               o
                                                                                               o


                                                                                                    Page     3   of   3
                                                           A- 3


               TYPE FEL LAMP STANDARDS OF SPECTRAL IRRADIANCE - 1986


I .           Introduction

              NBS     supplies 1000-watt,         quartz-halogen          ,    modified type FEL
lamps           calibrated         for   spectral      irradiance.              These     lamps       are

calibrated               with     procedures     and      equipment           described      in       NBS

Special Publication SP 250-20,                      "Spectral Irradiance Calibrations

at NBS",                Walker,     J.   H. ,   Saunders, R. D.       ,       Jackson, J. K.      ,   and

McSparron, D. A., 1987.

II    .       Lamp Description

              Type      FEL lamps are 1000-watt,            clear bulb,           quartz-halogen,

tungsten              coiled-coil filament (CC-8) lamps.                       They have a        rated

life of 500 hours at 120 volts.                        The lamps are manufactured with

a     two pin base.               Before calibration,         the lamp base is converted

to a medium bipost base and the base structure is encapsulated in

an            epoxy-ceramic compound (see Figure              1) .        The posts that              form

the medium bipost base are 6.35 mm (1/4 in) diameter                                    cylindrical

stainless               steel     rods that extend 20.64 mm (13/16 in)                     from       the

bottom of the molded base. The posts are spaced 22.23 mm (7/8 in)

between              centers.      A metal plate bearing the lamp                  identification

number              and indicating the electrical polarity is attached to the

rear            surface (the side facing away from the radiometer) of                                 the

molded lamp base.
III       .    Preparation and Screening

               Before     calibration all modified type FEL lamps are seasoned

on direct current for 40 hours at 120 volts dc.                                   The lamp output

is            then monitored at 654.6 nm for a 24 hour period to                          determine



                                                    A-4


the lamp's drift rate. Only lamps exhibiting a drift rate of less

than 0.5% for this period are selected for calibration (about 10%

of the last 200 lamps have failed this test)

        Because           previously       issued      type DXW lamps      were         found        to

occasionally              have     emission        lines   and   absorption        bands,           all

modified type FEL lamps are spectrally scanned from 250 to 800 nm

(0.04 - 0.08 nm bandpass). None of the approximately 400 type FEL

lamps        checked        to     date has exhibited either emission                   lines        or

absorption bands.

        At        the     working distance of 50.0 cm,                the irradiance           field

from     type           FEL lamps has been observed to be                non-uniform           to     a

small        extent.        The amount of non-uniformity varies from lamp                            to

lamp.        At    8 00   nm,     lamps are rotated in pitch and yaw from                      their

aligned           position.         For rotations of ± 1°         ,     lamps which show              a

departure           of     more     than 1% from the irradiance at                the     aligned

position           are     rejected for           calibration    (about 20% of the              last

2 00   lamps tested have failed this test)

IV.     Orientation

        Prior           to calibration,           modified type FEL lamps are oriented

as      follows:            the     lamp     is     positioned    base     down     with            its

identification              plate facing away from the                measuring     instrument

and     with        its     base     posts        vertical.      These     posts        are     made

perpendicular              to     and equidistant from the optical axis                   of        the

measuring instrument.                  The lower end of the base's positive post

is set 9.53 cm             (approximately 3.75 in) below the horizontal plane

containing the optical axis.                       The plane tangent to both posts, on

the     side of the posts nearest the measuring instrument,                               is        set

perpendicular              to the optical axis and to a distance of                      50.0        cm


                                                     A-5


from    the    limiting aperture of the measuring        instrument.       Note

that this alignment fixes the lamp base posts,           not the filament,

relative to the optical axis of the measuring instrument.                It is

possible for the center of the lamp filament to be several mm off

the optical axis with the lamp correctly aligned.

V.     Operation
       Modified    type FEL lamps are calibrated while        operating       on

direct current with the designated contact at positive potential.

The    exact    operating current (set to the nearest 0.1 ampere)              is

determined       for each test lamp by matching its radiant output            to

the    working standard lamps at 654.6 nm.          Typically currents         in

the range of 7.8 - 8.0 amperes are used.           Electrical measurements

of     lamp    operating     current are made   potent iometrically      to    an

accuracy of 0.01%.          After positioning and alignment,       the     lamps

are slowly (30 seconds) brought up to their designated electrical

operating       points     and   allowed   to stabilize for   at   least      ten

minutes before irradiance measurements are made.


Modified Type FEL

    FIGURE A-1

      A-7




APPENDIX B

FASCAL DESCRIPTION IN

OPTICAL RADIATION NEWS




                         A-




      Optical Radiation
                                Prepared by the staffs of the Optical Radiation and the Radiometric Physics Sections


      lleuis                   of NBS to report on items of interest in optical radiation measurements Inquiries may
                               be directed to Robert L Booker. B308 Metrology Bldg NBS. Washington. D C 20234
                               (301)   921-3864
                                                                                    ,




           U.S. DEPARTMENT OF      COMMERCE National Bureau of Standards
NO,   18                                                                                                   November 1976


                                                FASCAL

     The Facility for Automated Spectroradiometric Cal ibrations (FASCAL) the most recent         ,


and ambitious product of the Optical Radiation Section's automation efforts, has reached a
stage of development whereby routine spectral irradiance calibrations have been automati-
cally performed on this equipment since June.

      Since there have been no previously published descriptions of this facility, its main
technical features will be described here in some detail along with a description of current
usage




               Figure 1.       OPTICAL ARRANGEMENT OF FASCAL SYSTEM
                                                Top Vim




                                               B-1


     The FASCAL facility incorporates all of the usual elements required for precision
temperature-based radiometry. They are configured in a linear arrangement, dominated by a
heavy truss bridge structure 7.3 m long supporting a pair of ground 1^-inch diameter stain-
less steel rails.  These rails were carefully aligned by a laser beam to within ±.03 mm
tolerance in straightness and parallelism. Riding the rails on linear ball bushings is an
instrument carriage in the form of a rectangular box 240 cm long, 68 cm wide and 50 cm in
height.  All optical elements, dispersers and detectors are mounted within the carriage and
can be positioned along the track to intercept the radiation from various radiation sources
placed at stationary points alongside the rail structure. There are twenty-five available
source mounting stations spaced along the length of the structure.

     The instrument carriage is driven through roller chains by a digital servo-positioning
system and may be automatically positioned with a resolution of 0.1 mm and a repeatability
of 0.01 mm.  Positioning speed is sufficiently rapid that an average move between two sta-
tions takes only about two seconds. The actual carriage position is tracked by an incre-
mental rotary encoder which has a digital visual display. The digital position information
is also entered into a minicomputer.  There is a unique central position, designated the
"home" position, to which the carriage may be driven at any desired time to verify the func-
tioning of the incremental encoder and to reference it to an absolute scale.

     The instrument carriage is divided into two compartments. One is light-tight and
houses detectors, and the other contains optics and associated electronics. The latter
compartment is almost entirely enclosed to minimize dust collection and scattered light.
The optical arrangement of the instrument carriage is shown schematically in Figure 1.
The dispersing element is a prism-grating double monochromator , mounted so that the exit
slit is within the light-tight detector compartment. Monochromatic radiation from the exit
slit can be directed to either of two detectors on a detector platform that can be posi-
tioned remotely. Radiation in the visible and ultraviolet is detected by a thermoelectri-
cally cooled photomultiplier having an extended S-20 response, while infrared radiation is
detected by a thermoelectrically cooled PbS detector placed at the focus of an elliptical
mirror. The wavelength of the monochromator may be remotely set by a high-speed stepping
motor with a resolution of .025 nm through a range of 200 nm to 2500 nm. An absolute
encoder having .025 nm resolution permits the actual wavelength setting to be visually
displayed and entered into the computer. A He-Ne laser, also mounted on the detector
platform, can be automatically positioned so that its beam passes through the monochromator
and optics in the reverse direction to facilitate alignment of optics and sources.

     The fore-optics are arranged to enable measurements to be made on either radiance or
irradiance sources. Radiance sources are focused on the entrance slit by a 6-inch diameter
spherical mirror with the optical path being turned approximately 90° by a flat diagonal
mirror.  The spherical mirror is rotated a few degrees for irradiance measurements. This
allows the exit aperture of a small integrating sphere to be imaged on the entrance slit
of the monochromator.  Irradiance sources are placed 50 cm from the entrance aperture of
the integrating sphere, and extensive light baffling of the irradiance sources and sphere
minimizes the effects of scattered light. A motor-driven chopper is positioned in the
optical path when the PbS detector is used.

      The monochromator entrance slit is almost completely inaccessible to direct viewing
due to the enclosures, baffling and closely packed optical elements and associated equip-
ment.   To provide a view of this slit, a closed-circuit television (CCTV) camera is mounted
within the carriage and focused on the monochromator entrance slit through a small flat
mirror mounted near the 6-inch spherical mirror. This has been invaluable in the initial
alignment of radiance sources and in monitoring the positioning of the source image on the
slit (or slit mask used to limit the slit height) during the course of experiments. The
image of the entrance slit is magnified some twenty-five times such that the notch on
tungsten strip lamps imaged onto the slit is readily observable on the monitor screens.

     The instrument carriage also houses ancillary equipment such as power supplies for the
thermoelectric coolers, a remotely programmable high-voltage power supply for the photo-
multiplier, and an automatic photoelectric pyrometer. The latter is focused on the radi-
ance sources, including a variable-temperature, graphite-tube blackbody source that occupies
the "home" position.


                                            B-2


     Cables from all equipment housed in the instrument carriage are bundled and passed
through the bottom of the carriage, where they ride in a smooth trough between the rails
as the carriage passes back and forth.  All control and measurement cables from the car-
riage and source supplies lead to the operator's console.

     Measuring instruments and equipment to communicate with the operator and the computer
are housed in the console.  The operator interface consists of analog and digital displays,
a CCTV monitor displaying the monochromator entrance slit and a CRT terminal and keyboard.
Instrumentation includes a 5h digit DVM, a lock-in amplifier, a picoammeter, and remote
controls for eight source power supplies. A MIDAS system 1 2 provides the interface between
                                                          '



instruments and computer. All measurement signals are multiplexed into the DVM through the
MIDAS scanner, and all instruments may be remotely programmed and controlled through MIDAS
modules.  In addition, the current supplied to the lamp sources can be automatically mon-
itored and controlled.

     The MIDAS controller communicates serially at a rate of 1200 baud with a minicomputer
having 32 K of core memory.  The computer is equipped with a high-speed disk system for
program and data file storage.  It is operated in a time-shared mode so that it can service
other experiments, in addition to FASCAL, simultaneously.  Programming is done exclusively
in BASIC interactive language.

     FASCAL is currently being used for routine spectral irradiance calibrations.  These
calibrations are carried out on groups of twelve 1000 W tungsten-halogen lamps preselected
for stability, spectral composition, and directional uniformity.  Three lamps from the group
and one of our in-house standards (calibrated as described in the soon-to-be-published NBS
Tech Note 594-13) are mounted in four of the outer row of lamp stations shown in Figure 1.
Lamp alignment is accomplished with "reverse optics" using the laser in the detector com-
partment and a special alignment jig that is interchangeable with the integrating sphere.
This jig includes a diagonal mirror that directs the laser beam to the lamp station for
positioning the lamp in the plane perpendicular to the optical axis, and a 50 cm arm termi-
nating in a dial gauge for setting the lamp-to-detector distance. Using the integrating
sphere input to the monochromator, these four lamps are then intercompared automatically by
FASCAL at our twenty-six customary wavelengths. Then another three lamps and a different
in-house standard are measured in the same way. This process is performed sixteen times,
with permutations of lamps and stations, until each of the twelve lamps has been compared
against each in-house standard and each of the sixteen lamps has been measured in each of
the four lamp stations.  The redundancy of these measurements permits us to sense any
systematic errors.  For example, any dependence upon lamp station, or discrepancy among our
four in-house standards would be thoroughly investigated.

     We are now in the process of adding routine spectral radiance calibrations to FASCAL'
repertoire.  This is a more complicated problem requiring the rest of the features of
FASCAL and we hope to report on these calibrations in the near future.




Optical Radiation News, No.   8   (March 1975).

C. H. Popenoe and M. S. Campbell, MIDAS, Modular Interactive Data Acquisition System   -
Description and Specification, NBS Tech Note 790 (August 1973).




                                          B-3




APPENDIX C

DETAILED PROCEDURES FOR

ROUTINE SPECTRAL IRRADIANCE
CALIBRATIONS




                    TABLE OF CONTENTS   -   APPENDIX C


A.   LAMP PREPARATION                                     C-l

B.   ALIGNMENT INSTRUMENTATION                            C-2

      1.   HeNe Laser                                     C-2

      2.   Averaging Sphere                              ..C-2

      3.   Plane Mirror Mount                             C-2

      4.   Lamp Socket                                    C-2

      5.   Alignment Jig                                   C-3

C.   ALIGNMENT                                             C-3

      1.   Generalized Alignment Description               C-3

      2.   Detailed Alignment                              C-3

D.   LAMP OPERATION                                       C-5

E.   LAMP SCREENING                                       C-5

      1.   Goniometric Scans                              C-5

      2.   Lamp Stability                                 C-6

      3.   Spectral Scans                                 C-7

F.   CALIBRATION PROCEDURES                               C-8

      1.   Turn On Procedure                              C-8

      2.   Start Up Procedure                             C-8

      3.   Data Taking Procedure                         C-10

      4.   Data   Reduction                              C-13




DETAILED PROCEDURES FOR ROUTINE SPECTRAL IRRADIANCE CALIBRATIONS


A.    LAMP PREPARATION

           The     lamps        issued by the     N.B.S.     as     standards of spectral
irradiance              are    commercially      available        1000   W,   clear     quartz

envelope,           tungsten-halogen,            coiled-coil        filament lamps       (ANSI

designation FEL) modified to a medium bipost base (Figure C-l)
           Unmodified           lamps    as   received from        the   manufacturer      are

inspected for clarity of envelope,                        for symmetry of filament, and

for        electrical continuity.               The lamps are annealed (run at             120

V     dc            with the long filament support at positive                   potential)

for 40 hr          (8    %    of their rated life)    .     The lamps are then          potted
to a medium bipost base.                      Figure C-2 shows the exploded view            of

the mechanical modifications.

           After        potting,        the lamps are again visually inspected             and

electrically checked.                    The lamps are cleaned           with ethyl alcohol

and a lint free cloth.                   They are then burned for 10-15 hr at              100

V dc to cure the potting materials.                        The lamps are again cleaned

with        ethyl alcohol to remove any deposits from the outgassing of

the potting materials.
************************ CAUTION ********************************

At     no        time should one's fingers come in contact with                   the     lamp

envelope. The contamination of the lamp envelope by any substance

can        cause permanent etching of that surface at the high tempera-

tures at which these lamps operate. Care should also be taken not

to     look        directly at these lamps because of possible eye                      damage

due to the ultraviolet transmission of the quartz envelope.
******************************************************************


                                                C-l


B.    ALIGNMENT INSTRUMENTATION
        1.        A HeNe laser       .   mounted in the detector compartment,                      is

turned on, allowed to stabilize for 20 min, and positioned at the

exit     slit of the spectroradiometer                 .   With the wavelength set at

632.8 nm and a 0.8 by 0.8 mm mask centered in the entrance                                      slit,

the     laser          is     adjusted at the exit slit until          its       beam           exits

centered          in        the   0.8 by 0.8 mm mask.        This    beam       defines           the

optical axis of the spectroradiometer for alignment purposes.
************************ CAUTION ********************************

Care     should             be taken to avoid any direct eye contact                     with     the

laser beam.
*****************************************************************
                                                                                     2
        2.   A 3.8 mm diameter averaging sphere               ,   with a    1   cm        circular

entrance           aperture and (at approximately 100°) a              3    by 12 mm             exit

port,        is       used to collect the flux from the spectral                     irradiance

sources

        3.        A plane mirror mount       ,    which has a kinematically designed

ball     and slot base which is interchangeable with the base of the

averaging sphere,                  has a plane mirror mounted so that the                       laser

beam     reflected from it traces a line that would be perpendicular

to and centered on the averaging sphere entrance aperture.

        4.        A     lamp socket (see Figure C-3) was especially designed

for these lamps.                  It is kinematic in design,        fixing the positive

lamp     post in a 90° »V notch with a stop plate at the bottom                                    to

fix the lamp height,                 and a horizontal wedge on the negative post

permitting only lateral movement of that post.                        Each post is held

in position with spring-loaded plungers.



                                                 C-2


        5.      An        alignment     jig     (see Figure C-4)        is     described             in

Section C.2.


C.    ALIGNMENT
        1.    Generalized Alignment Description
        The     lamps are mounted vertically,                   base down and       with            the

brass         identification           plate     facing       away   from     the     measuring

instrument.              For alignment purposes,             the alignment center of the

lamp     is     taken to be a point in a plane that is tangent                            to        the

lamp     base       posts on the side of the lamp nearest                     the     measuring

instrument.               This point is equidistant from the two posts and at

a     distance of 95 mm (3.75 in) from the base of the positive                                     (+)

post.        With the optical axis intersecting the plane at the point,

the     plane        is     set perpendicular to the optical axis                   and        to     a

distance        of 50.0 cm from the entrance aperture of the                          measuring
instrument

        2.    Detailed Alignment

        To     aid        in alignment,        an alignment jig is used.               The          jig

contains        a glass plate          mounted so that one surface of the                      plate

falls        in the plane tangent to the surfaces of the base posts                                  on

the     side        of     the posts     nearest       the     measuring      instrument.             A

crosshair           has been marked on the plate 9.5 cm above the positive

post     and        equidistant between the posts (at the                    height       of        the

point)

        With the mirror mount in place of the averaging sphere:

              (a)         The   alignment jig is mounted vertically                   and      then

adjusted        in height and in lateral translation until the                            optical

axis (defined by the laser beam)                     is centered on the crosshair.



                                               C-3


             (b)        The alignment jig is then adjusted in pitch and                                yaw

until       the     laser          beam is reflected back           on   to     itself.            This

retroref lection               is best determined as far back along the optical

axis as is possible, about 50 cm on FASCAL.

             (c)    The plane mirror mount is replaced with the averaging

sphere      mount         and the 50.0 cm calibration distance                       is    measured

from the averaging sphere entrance aperture to the plane                                    tangent

to the near surface of the alignment jig's posts.

            Note that this alignment fixes the lamp base's posts (and

the      lamp      socket          in     which they are mounted)         relative          to         the

optical           axis        of    the     measuring     system.        This     permits              the

interchange of these lamps without the necessity of                                  realignment.

It       should also be noted that the center of the lamp filament may

be       several        millimeters off the optical axis when                    the        lamp        is

properly aligned.
             (d)         Iris        diaphram baffles are placed between the                       lamp

and the mirror mount and centered on the laser beam.                                  This limits

the       sphere's        field         of view to just the lamp and             the        adjacent

area

             (e)         The        spectroradiometer is moved to             the         next     lamp

position          and     the procedures are repeated.                   When all four             lamp

positions          are aligned,             partitions are placed between                  the     lamp

mounts to eliminate lamp interref lections                     .     At a distance of              3    to

4    M   behind         the        lamps,    black     velveteen     cloth      is        draped        on

stanchions to minimize any back scattering.




                                                 C-4


D.    LAMP OPERATION

        These lamps are calibrated while operating on direct current

with      the          designated       contact,       as    marked        on      its      brass

identification plate, at positive potential.                          The exact operating

current        is determined for each test lamp by matching its radiant

output to the average output of the working standards at 654.6 nm

and then adjusting it to the nearest 0.1 A towards a match at                                    3 00


nm.     Typically             currents in the range of 7.8 to 8.0 A are                        used.

Electrical        measurements           of a lamp's operating current are                      made

potentiometrically to an accuracy of 0.01                        %.   After       positioning

and alignment,               the lamps are slowly (30 sec) brought up to their

designated            electrical       operating point and allowed to                   stabilize

for at least 10 min before irradiance measurements are made.


E.    LAMP SCREENING

            1.   Goniometric Scans
        Small         angular     changes (±1°) in the aligned                  positions         of

these     lamps can cause significant changes (greater than                               1%)     in

their     viewed         output.        These      changes      can   be       caused     by     the

shadowing of one coil by another and by the non-uniformity in the

lamp envelope's transmission.                    To check for these variations, the

lamp is mounted in a cradle so that its                         center     (a    point located

half     the      diameter of the lamp base posts towards the center                              of

the     lamp from the lamp's aligned position) is at the                            center        of

rotation         of     the     cradle's     two      angular     rotations:        about        the

horizontal            axis     which    is   perpendicular to            the     optical        axis

(pitch) ,        and     about the vertical axis which is perpendicular                           to




                                                C-5


the optical axis (yaw)                   .        Goniometric scans are made at 800 nm and
                                                                   2
at a distance of 50.0 cm from a                          1    cm       circular entrance aperture.

        The         computer            program        used        for       these     measurements            is

"   JKJMAP"   .          This     program            monitors          the     lamp's     current        while

measurements              of     the lamp's output are made at                          0.5°     increments

over ± 1.5° by ± 1.5°                        rotations in pitch and yaw.                       Measurements

begin        at the (0°,0°) position - the aligned                                   position,     traverse

out to (+1. 5° ,+1. 5°)             ,        measure and step in 0.5°                   increments        over

the mapping area passing through (0°,0°) and returning to (0°,0°)

after        the        (-1 . 5° , -1 . 5° )        measurement.               The     signals     at     each

measured position are then normalized to the average of the three
(0°,0°) measurements.                         The matrix representation of this data is

output        to a printer.                       Lamps exhibiting changes of more than 1%

over ± 1° changes in pitch and yaw are rejected for calibration.


                   2.    Lamp Stability

        Stability              measurements            are made in order to determine                         the

approximate drift rates of each lamp.                                    The measurements are            made
at 654.6 and 300 nm.                         The computer program used to perform these

measurements is "RADCAL"                      .      The program sets lamp currents,                      sets

wavelength,              positions            the spectroradiometer in front of each of

the     sources,            takes        the detector readings for the lamps                            and     a

shutter position,                 and performs the calculations to determine the

ratios of the test lamps to a stable reference lamp.

        The        test lamps are aligned and are allowed to                                   operate        for

about        one        hour     at an operating current                       of     approximately           7.9

A.     The reference lamp is then turned on and allowed to stabilize

for     20    min.          The radiometric outputs of the test lamps are then



                                                       C-6


measured          at      654.6      and 300 nm relative to             the        output        of    the

reference           lamp.          The reference lamp is then turned off and                            the

test lamps are left on overnight. The next day the reference lamp

is     turned back on and the radiometric outputs of the test                                         lamps

and      the reference lamp are again compared.                          Lamps that              exhibit

changes           of greater than          0.5    %   in output over a 24 hr period                      at

654.6        nm     are         either retested for       stability           or     rejected           for

calibration.

                   3 .   Spectral Scans

          Measurements are made by taking a continuous analog scan of
the      lamp       output         with   0.02 mm slit widths            (0.04           to     0.08     nm

bandpasses)               from 250 to 800 nm at a scanning rate of 20                            nm     per

min.

          Spectral              scans of early lamps of this type (quartz-halogen

type      DXW)           revealed the frequent presence             of        several           emission

lines        and an irregular shaped absorption band centered near                                      279

nm.       The most frequently observed emission lines were attributed

to     the      presence of the neutral atoms of sodium                            and        aluminium,

impurities               apparently       introduced       during        the         manufacturing
process.            The         emission lines appeared as doublets at 308.2                            and

309.3        nm (Al)        ,     394.4 and 396.2 nm (Al) and 589.0 and 589.6                            nm

(Na) .        All of the emission lines were small (less than 20% above

the      continuum              with a 0.05      nm   bandpass).         Occasionally                 other

smaller         emission           lines (less than 5% above the continuum)                            were

observed,           but were not attributed to any specific impurity.                                   The

absorption band at 279 nm was approximately                         4    nm wide and in some

lamps,        the peak absorption was observed to be as large as 60% of

the interpolated continuum output of the lamp.                                 This           absorption


band         was        observed     to       vary     with   burning   time.        Of      the

approximately 4 00 type FEL lamps                       scanned to date,    no absorption

bands or emission lines have been detected.


F.   CALIBRATION PROCEDURES

       The         calibration is performed on the Facility for                      Automatic

Spectroradiometric Calibrations (FASCAL)
       1.      Turn On Procedure

                   a.    Turn   on    HeNe alignment laser - needs              20     min     to

                         stabilize.

                   b.    Turn on wavelength drive.

                   c.    Turn   on monochromater positioning motor and set to

                         reference.

                   d.    Turn on potentiometer null detector.

                   e.    Turn on CRT for manual interaction with MIDAS.

                   f.    Turn on computer CRT and printer.


       2 .     Start Up Procedure

                   a.    Move   sector disk out of the optical path and                      lock

                         it in place.

                   b.    Replace the      2    mm wide slit mask with the 0.8 by 0.8
                        mm mask.

                   c.    Remove the scattered light baffles and partitions.

                   d.    Replace the averaging sphere mount with the                      mirror

                        mount




                                                 C-8


 - After the laser has been on for at least 20 min -

e.    Set       the     wavelength to 632.8 nm and                          position       the

      HeNe          laser at the exit slit so that it                          exits       the

      monochromater                 centered          in       the    0.8     by     0.8    mm

      entrance slit mask.

f.    Position the spectroradiometer in front of position

      #    4   and install the alignment jig (see Section C

      Alignment)

g.    Align          position        #    4    and install the iris                 diaphram

      centered          on the laser defined optical axis                             -    move

      to position #3.

h.    Align position            #    3    ,#    2,   and   #    1    in turn, centering

      the       iris baffles on the optical axis before moving

      to the next position.

i.    Install          partitions between the lamps to                             eliminate
      lamp           interref lections               and       position        background
      stanchions to minimize back scattering.

j .   Turn          off the laser,             position the            photomultiplier
      (PM)      tube at the monochromater exit slit,                                and open

      the PM shutter,

k.    Move the specrtoradiometer to a position beyond the

      lamp          positions        where one has easy access                       to     the

      fore-optics.

1.    Replace           the     alignment            mirror          mount     with        the

      averaging sphere mount and place the cowl with                                       the

      55       mm     wide by       36    mm high slot over the                    averaging




                                    C-9


            sphere       housing           to minimize             the     scattered             light

            entering the sphere's entrance aperture,

       m.   Replace the 0.8 by 0.8 mm mask with the                                2 . 0   mm wide
            mask.

       n.   Insert       the        lamps        to    be     calibrated           into        their
            appropriate             positions.

       o.   Insert the program disk into the disk drive,                                       bring

            up    the     computer           system,          and        load     the        program
            "IRRCAL".           This program reads lamp currents,                                 sets

            wavelengths, sets PM tube voltages or PbS amplifier

            ranges,       moves the spectroradiometer and reads                                    the

            system voltage outputs for each of the four                                       lamps,

            and     stores - wavelength,                      cumulative burning hours

            on     the     standard          lamp,           and    the     system           voltage
            outputs (average full scale minus average                                      shutter)

            for     each       of the four lamps (three tests                              and     one

            standard)


3 .   Data Taking Procedure

       a.   Turn     on the lamp power supplies                           and slowly             bring

            the lamps up to their operating currents by turning

            them all to         3    A,     then       5 A,    then 6.5 A, and finally

            to their operating currents.                            Record and store the

            computer       clock           'ON        TIME    '.     Open       the        standard

            lamp's       time        file and read and                   record        the       total

            burning hours to date for this standard.
       b.   While the lamps are stabilizing (20 min)                               ,       document

            in    the data book pertinent information such as run



                                          C-10


                      identification             number (Block              #     -    see Appendix       D)

                      the       lamps being run,                the positions in                 which    the

                      lamps are mounted, and the lamp operating currents.

               c.     Check           to    see if the 'system shutter                    1
                                                                                              agrees     with
                      the       'true        shutter'       (footnote           1) .      This      is   done

                      biweekly             and at ultraviolet               (250         nm) ,      visible

                      (654.6 nm) , and infrared (1300 nm) wavelengths.

               d.     Calibrate            the   DVM       versus          the         potentiometer       to

                      insure accurate lamp current readings.

               e.     Measurement Seguence
                                      Move to position            #    4

                     Set lamp currents - Read lamp voltages

                                                      I

               Read data file
                                  -   wavelength
                                  -    PM tube voltage or PbS amplifier range
                                  - #      samples per match
                                  - #      matches
                                  -    acceptable precision                (3cr       precisions ranging

from       0.4 % at 250 nm to 0.1 % at 654.6 nm to 0.3 % at 1700 nm to

1.0    %   at 2400 nm)

                                                      II

               Set wavelength

               Set     PM       tube        voltage        or    PbS       amplifier             range/phase

               amplifier

               Read/set lamp currents

               Wait    -    3   sec,        10 sec if the PM tube voltage is changed

               more        than        50 V.


                                                 C-ll


                                              Ill

             Read/set lamp currents
             Move/read
                          - shutter

                          -   position        #       4            \

                          -   position        #       3                \       repeat   (#   matches
                          -   position        #       2                /                        times)

                          -   position        #       1            /

                          -   shutter

             Move to position        #   4

             Read/record computer clock time
             Print results
                          -   wavelength
                          -   position        #       1   through      #   4

                                 -   average                full       scale       reading       minus
                                     average shutter
                                 -   standard               deviation of the full                scale

                                     matches

                                              IV

Option   -   If any standard deviation of the full scale matches                                       is

greater than the 'acceptable precision                       1
                                                                 then you can repeat              Part

III or you can continue to Part V.

                                                  V

             Store data
                  -   wavelength
                  -   cumulative burning hours on the standard lamp




                                             C-12


                  -   position       #    1    through       #    4

                                 -       average           full        scale     readings       minus
                                         average shutter


                                                VI

             Go to Part   I   unless
                  -   last PM data point
                                 - set lamp currents / read lamp voltages

                                 - shutter PM tube

                                 -       position PbS cell at spectroradiometer

                                         exit slit
                                 -       position and activate sector disk
                                 - go to             Part    I

                  - last PbS data point

                                 - set lamp currents / read lamp                            voltages
                                 - turn down lamps slowly                         (set 6.5,       5.0,

                                         3.0,    0.0 A)

                                 - turn              off     lamps.            Run time added       to

                                         standard lamp time file.
                                 -       if     it is the end of the day then turn

                                         off          equipment            (See      -   Turn       on

                                         Procedures          -    Section F.I.),          otherwise

                                         turn on the laser, wait 20 min, remove

                                         lamps, and go to Section F.2.a.


     4 .   Data Reduction

     The initial data reduction program                               used is "IRREDR".           This

program     first calculates the standard lamp's spectral irradiance

by applying a time-dependent drift equation (determined from                                       the


                                               C-13


time     drift       history           of        the        standard        lamp    -     see       Main            Text

section VIII)         .       Then the spectral irradiance of the test lamps is

determined           by       applying Equation (14) from section IX. C                                    of        the

Main Text.

        Since        the       output from the averaging sphere is                                  homogeneous

and nonpolarized,                   each lamp is viewed by the system as virtually

identical.            Because          of        this,            the     measurement          is     a         'null

comparison      1
                      and       the systematic corrections tend to cancel                                           out.

One     variation             to take into account is the                          lamp    position.                 The

background,           the       area        viewed by the sphere in addition                               to        the

lamp,    is different in each of the lamp positions.                                       The difference

in     the assignments to each test lamp in each position                                             is        under

statistical           control.          To        date,           these     errors have             been        small

relative to the transfer precisions and corrections have not been

necessary.           See Appendix D (Data Reduction and Quality Control)




Footnote        1.        -   The     'system              shutter'        is taken after             a        12     cm

translational movement of the spectroradiometer is made from                                                         the

aligned position in position                           #    4.      This results in the averaging

sphere        viewing the blackened back side of the position                                         #    4        iris

diaphram baffle.                    The signal taken in this position, relative to

the full scale reading,                      is compared to the signals obtained when

the     spectroradiometer                   is     aligned              in each    of     the        four           lamp

positions           and       (i)     that position's iris diaphram is                               blocked

eliminating           all       direct radiation from                       reaching       the        averaging

sphere        entrance          aperture and (ii) a 'stray light                           '
                                                                                                    measurement
where     a    black rod (the same diameter as the lamp) is placed half


                                                           C-14


way between the lamp and the sphere entrance aperture           -   blocking

all   direct radiation from the lamp from reaching        the       averaging

sphere aperture.       The difference between the 'system shutter' and

the   'blocking shutter' is negligible (well within our ability to

measure   at   these     levels),   however,   if   the   'stray       light'

measurement differs from the 'system shutter',        the source of the

stray light is located and the appropriate shielding/baffling              is

added to minimize this effect.




                                    C-15


MODIFIED TYPE FEL

  FIGURE C-1

     C-16


                           FEL LAMP
                (as supplied by the manufacturer)




      (



                     BRASS ADAPTERS



                  STAINLESS STEEL RODS

                    1/4' dla XI 1/2" long




FEL MODIFICATION



   FIGURE C-2



     C-17


C-18


                  FRDNT VIEW                     SIDE     VIEW


SCRIBED MARK
TD LDCATE __                           FLAT GLASS
PTICAL AXIS                           PLATE FIXED
HEIGHT
                                        PARALLEL
                                      TD PLANE DF
                                                                 3.3125
                                        TVD RDDS

                                        EPDXY
                                    ENCAPSULATING
    3,750±,005
                                      CDMPDUND
                                                                       f
                                                                 0,875


                                                                 0,8125


         0,875±,005   -A                                    0,250


                           1,875                           -   0.750

                           ALL DIMENSIONS ARE IN INCHES



                                    ALIGNMENT JIG



                                   FIGURE C-4




                                    C-19




APPENDIX D
DATA REDUCTION AND

QUALITY CONTROL




                       TABLE OF CONTENTS - APPENDIX D


                                                        Page

A.   Data Reduction.                                    D-sl

B.   Quality Control                                    D-4




                                                                    APPENDIX D
                                      Data Reduction and Quality Control


A.          Data Reduction

              Test              lamps are measured in groups of 12 in a                             statistically

designed                   experiment against the four primary                             working           standards

(E^^          through                 E       )     which     embody      the    NBS     scale     of         spectral
                                          4

irradiance.                         For routine spectral irradiance calibrations, FASCAL

is configured with four measuring positions,                                              denoted P            through
                                                                                                         1

P       .     A complete calibration of a group of test lamps (denoted
    4

through                T        ^    ^s       P er f° rmec^   in     16 measurement blocks,             each        block
                           12
consisting of three test lamps and one standard lamp.                                                   Each block

includes                   a    comparison of the test and standard lamps at each                                      of

the           31       wavelengths                    at which values are              reported.        Table         D-l

indicates                      the positions occupied by the standard and test                                      lamps

for each of the 16 blocks.                                          Note that each test lamp is measured

four times                      and           that it is measured once                 against     each        of     the

primary working standards and once in each of                                              the four measuring

positions

              In        analyzing                   the data from the calibration of a                       group     of

twelve                test lamps,                    measured spectral irradiances for each                          test

lamp are first computed according to the equation:

                                = f*(S
                                                  TL/S pws
              E       (TL)                                   )*E (PWS)             (1)
                  X                                             x


where:

E^(TL)                is the measured spectral irradiance of a test lamp,

f is          the linearity-range factor correction,




                                                                    D-l


              is the signal ratio of the test lamp-primary                                             working
S
    TL/S pws
         standard comparison, and

E^(PWS)        is     the assigned spectral                irradiance                 of        the     primary
        working standard.

This        equation is the same as Equation (14)                        ,        Section IX                of     the

main        text.      The     assigned spectral irradiances of                                  the        primary

working        standard        lamps,         E^(PWS),           are         corrected                for        drift

according to Equation (10)               ,    Section VIII, before the computations

indicated           above are performed.                 Each block shown in                          Table        D-l

yields        three     such     equations at each of the 31                               wavelengths              of

calibration.            Thus     the     total          experiment               yields          48     measured

spectral irradiances for test lamps at each wavelength.

        In     order     to analyze the data to                   determine                 if        systematic

effects due to the particular standards used (departures from its

assigned        spectral        irradiance) or due to the specific                                     positions

the     lamps        occupied     during          the    measurements                     are     present,           a

mathematical           model     of     the       experiment           as         a       whole        has       been

formulated.           Each of the measured spectral irradiances is assumed

to have resulted from an equation of the form:

                E^ (TL-Measured)             =     E^ (TL) +Ax +Bx +Cx
                                                                  1          2        3

                                                            +D         +Ey +Fy                                     (2)
                                                                 y;L         2        3



where:

E^(TL)       is the spectral irradiance due to the test lamp,

A,     B,     and C are coefficients that designate which standard lamp

            is being used,




                                                 D-2


x^,    x       ,    and x 3 are independent variables equal to the difference
           2

               in measurements against standards E
                                                                                                      2
                                                                                                          and   E^^    (E       -E^       ,
                                                                                                                                               E
                                                                                                                                                   3
                                                                                                                                                        and

               E^ (E -E                 ,    and E           and E        (E ~E                   respectively,
                          3        1)                4               ±         4        1)

D,     E,           and        F        are coefficients that designate which                                                        measuring
               position the test lamp is occupying, and

y^,            y2   ,         and           y^     are        independent                     variables                equal              to            the

               difference in mesurements made with the lamp in postions                                                                                   P

               and P.
                          12   (P -P_),
                                             1'
                                                     P_
                                                         3
                                                              and    P.
                                                                      1
                                                                           (P -P_ )
                                                                           x
                                                                                   3         1'
                                                                                                  ,       and P. and
                                                                                                                 4
                                                                                                                                 P.
                                                                                                                                  1
                                                                                                                                              (P.
                                                                                                                                              v
                                                                                                                                                  -P.)
                                                                                                                                                   41'

               respectively.


As     shown in Table D-2A, coefficient A assumes a value of                                                                                   +1        if

standard lamp E                             is being used,                0        if standard lamps E                                or E              are
                                    2                                                                                            3                 4

being used,                    or -1 if standard lamp                                  E.^    is being used.                         Similarly,

coefficients B and C assume values of +1,                                                                 0,    or -1 depending on

the standard lamp in use.                                       The position coefficients,                                            D,       E,       and

F,     similarly                    assume values of +1,                                0,            or -1,          depending on the
position of the test lamp, as shown in Table D-2B.                                                                          Note that the

standard lamp coefficients are introduced as a difference between

the        given standard and one of the group taken as reference,                                                                                      E^
This           procedure                    is    equivalent to taking the mean                                             of        the              four

standards                     as        the        reference               [E -E                      =- (x. +x 0 +x_ /4 ]            .                This
                                                                                   1         ave           l    2   3
                                                                                                                            )




procedure is necessary,                                      because in the self-contained experiment

of     the              transfer calibration of test lamps against                                                              the           primary

working standards,                                there is no information or guarantee that all

the        working                 standards are not                      misassigned.                           Only            differences

between their assignments can be detected.                                                                 Mathematically, it is

necessary to avoid                                attempting to work with an indeterminent                                                              set




                                                                    D-3


of      equations.                Similar     arguments    apply    for     the      position
coefficients
        Applying           this    model      to the set of measurements           shown      in

Table        D-l      gives        a set of 48 equations in 18            unknowns        - the
spectral irradiances of the twelve test lamps, the three standard

lamp coefficients,                 and the three position coefficients.               At each

of     the     31     wavelengths for which values are               measured,        the     48

simultaneous equations are solved by least squares methods.                                  The

results        of this fitting process give the best value of                        spectral

irradiance           for     each test lamp (equal to the mean               of     the     four

measured           values    - a feature of the design shown in Table                      D-l)

an     estimate of the precision of transfer (the standard deviation

of     the     spectral irradiance coefficients)               ,    an estimate       of     the

consistency           of     the     four     primary     working    standards,       and     an

estimate of any effects associated with the measuring                              positions.

The     estimate           of the precision of transfer is entered                  into     the

uncertainty estimate for a test lamp at the 3a level for the mean
of     the     four measurements (line Ill-b of Table V,                     in     the     main
document)



B.    Quality Control
        The        statistical information obtained from the least squares

fitting        process        is the key tool in the quality control                  of     the

measurement process.                 An assumption of this form of data analysis

is     that        all parameters,          spectral irradiance of          the    test      and

standard            lamps,         position     effects,      standard      lamp     effects,

equipment sensitivity,                 alignment procedures,         etc., are constant

over     the        course        of the measurements.        The    validity        of     this


                                               D-4


assumption        can be assessed from an examination of the                               residuals
of the least squares fits with statistical tests for                                  randomness.

Although        occasionally a                  block has shown unacceptable residuals,
repeat        measurements of this specific block have                        always         brought
the data into agreement.                        Presumably the occasional observance of

a     large     residual is due to a miss set alignment                          or        electrical

operating point for the test lamp.
       A      further assumption of this form of data analysis is                                  that

the     test     lamps           form       a    homogeneous       population,         i.e.,         the

variability           (standard deviation) is a uniform characteristic                                of

the     group     as a whole,                   not of an individual      lamp.            Again     the

randomness            of         the        residuals     of   the    least      squares            fits

demonstrates the validity of this assumption.

        The     standard lamp coefficients are essentially a measure of

the     departure           of        the       primary   working     standards        from        their

assigned        drift equations.                    In the course of using            the     primary

working        standards it is usual to observe a gradual deterioration

of the agreement among the four standards.                             When the range of the

disagreement reaches about 75% of the uncertainty with respect to

the        estimated            NBS     long       term    reproducibility,            a      primary

recalibration              of     the working standards is              indicated.            In     the

meantime,        it        lends        confidence        to the     measurements           that     the

standards        agree           to the sub 1% level when they are                    drifting        at

vastly different rates as shown in Table D-3
        The     position coefficients are essentially a measure of                                   the

differing stray light conditions at the four measuring positions.

In the data taken to date,                        the position coefficients have                   never



                                                    D-5


exceeded 0.4% and only rarely are they statistically significant.

Introduction of these coefficients in the additive form given                                        in

Equation           2    assumes that the source of stray light is independent

from     the lamp being measured.                    An equally plausible              assumption
would     be that the source of the stray light is the lamp                                  itself,

i.e.     unwanted             reflections from the lamp surrounds are                    reaching

the     measuring             instrument.          In this case the       stray         radiation

would     presumably              be proportional to the spectral irradiance                         of

the     lamp.            It can be shown that the additive model used                         is     an

adequate           approximation           to     the proportional case if             the        stray

radiation              effects     are     small.      As    noted   above,       the        effects

observed           are small and the additive model is therefore                         believed

to be adequate.

        One        further        quality        control technique is         used      in        these

measurements.                 It has been noted that test lamps are measured in

groups        of        12.      Usually two of these test            lamps      are     in-house

"check        standards".            These check standards serve two                   functions.

First, since they are measured repeatedly and thus have a history

that     can be compared with the present measurements,                              they insure

that the computer controlled measurements,                           data acquisition, and

data     reduction are continuing to function properly.                                They        also

guard     against             certain      forms of gross       error,     for       instance         a

reversal           of     the electrical operating polarity of                   the     standard

lamps     would           produce        about a 4% shift in their            values         in     the

visible       and         would     readily be detected as           an    anomaly           in     the

measured value of the check lamps.                          The second major function of

the     check standards is to act as backups to the primary                                  working

standards.               Since     their        history and drift behavior             are         well


established,   they can replace a primary working standard         should

one burn out or become unstable.      The alternative,     an   emergency

primary   calibration   of   a new lamp,   would   cause    unacceptable

delays to the ongoing calibration program.




                                D-7


                                     Table D-l
     Measurement    Design for Type FEL Spectral Irradiance Standards




Block

1
                    12
                   Pn

                   E-l
                             P_

                             T-l
                                  Position

                                             P_
                                              3

                                             T-2
                                                    P.
                                                     4

                                                    T-3

2                  T-4       E-l             T-5    T-6

3                  T-7       T-8             E-l    T-9

4                  T-10      T-ll            T-12   E-l



5                  E-2       T-4             T-7    T-10

6                  T-l       E-2             T-8    T-ll

7                  T-2       T-5             E-2    T-12

8                  T-3       T-6             T-9    E-2



9                  E-3       T-12            T-6    T-8

10                 T-9       E-3             T-10   T-2

11                 T-ll      T-3             E-3    T-4

12                 T-5       T-7             T-l    E-3



13                 E-4       T-9             T-ll   T-5

14                 T-12      E-4             T-3    T-7

15                 T-6      T-10             E-4    T-l

16                 T-8      T-2              T-4    E-4




                                    D-8


Standard Lamp              ABC Table D-2A

                       Standard Lamp Coefficients




                           10                 10
     E                    -1                -1      -1
         1

    E                                                0
         2

     E3                    0

     E.                    0                  0      1




                                 Table D-2B

                           Position Coefficients




                           1010
Position (Test Lamp)       D                  E      F

     P                    -1                -1      -1
         1

     P                                               0
         2

     P                     0
         3

     P,                    0                  0      1




                                D-9


                            Table D-3

               Standard Lamp Drift Rates

             (Percent change per 100 burning hours)



                                        Lamp

Wavelength            1           2             3      4
  (nm)

  250               0.5          4.3           4.0    4.8

  350               0.45         3.4           2.9    3.35

  450               0.4          2.9           2.3    2.55

  555               0.4          2.55          1.9    2.0

  654.6             0.4          2.35          1.6    1.65

  800               0.4          2.1           1.35   1.3

 1300                0.35        1.7           0.8    0.65

 1600                0.35        1.6           0.75   0.5




                                D-10


APPENDIX E
DEUTERIUM LAMP STANDARDS OF
SPECTRAL IRRADIANCE    - 1986




                   TABLE OF CONTENTS   -   APPENDIX E



                                                        Page

A.   Material                                           E-l

B.   Method of Calibration                              E-l

C.   Lamp Orientation and Operation                     E-2

D.   Uncertainty                                        E-4

References                                              E-6




                                               Appendix E
                  Deuterium Lamp Standards of Spectral Irradiance

                                                  1986



A.    Material

        Modified, commercially available deuterium lamps as shown in

Figure        E-l are supplied by NBS for this calibration.                               Each lamp
has     been        seasoned           for 100 hours at 300 mA        dc.          The     lamp    is

oriented so that changes of ±1° about this aligned position yield

a     minimum change in its radiation field at                      2 50    nm (see paragraph

C below)      .     The lamp is then potted in a medium bipost base.


B.    Method of Calibration

        The        deuterium           lamps    are calibrated on          the     Facility       for

Automated Spectroradiometric Calibrations (FASCAL)                                [1].     Spectral

irradiance              measurements are made at 10 nm intervals from 2 00                         nm

to     350        nm.      For       the spectral region from 250 nm                to     350    nm,

modified           type        FEL     guartz-halogen lamps are            used     as    transfer

standards.               Primary working standards E3 and E4                 [1]    and     special

working            standards WS-13 and WS-14 are used.                      For the        spectral

region        from 200 nm to 240 nm,                 deuterium lamp working               standards

D1339,        D1345,           D1347 and, D1373 are used.           The relative spectral

distribution              of     the     flux from       these   deuterium         lamp    working

standards           has been assigned from transfer measurements based                             on

the NBS spectral irradiance scale for the vacuum ultraviolet [2].

For     each        calibration run,             the relative      spectral         distribution

curve        of     the deuterium lamp working standards is normalized                             to

the type FEL standards at 250 nm and these normalized values                                      are


transfered to the test lamps.                          Test lamps are measured in groups

of      twelve        against       all eight of the working            standards        over     a

period eight days.                  Normally at least two check standards (lamps

that      have been previously measured,                     but are treated as          unknown
test       lamps        in the data reduction)             are included in the group             of

test lamps.


C   .   Lamp Orientation and Operation

          Deuterium          lamp        standards are mounted vertically              with     the

base       down       and       orientated         so that the      optical     axis     of     the

spectroradiometer passes perpendicularly through a plane                                 defined

by       the     front surfaces of the lamp base posts.                       Orientation        of

this plane is set in pitch and yaw to within ±0.1°.                               The optical

axis       also passes midway between the posts and 9.5 cm                         above        the

bottom of the posts.                     The defined plane          is set 50.0 cm from the

entrance          aperture          of     the    spectroradiometer.          Typically         the

radiation             field varies 2% or less for rotations of ±1° from                         the

aligned position.

          The     electrical circuit for operating the deuterium lamp                            is

shown in Figure E-2.                     The heater filament power is supplied by a

dc power supply (10 V,                     1.2 A).       The blue-tipped white lead from

the       lamp        is connected to the positive terminal of the                      filament

power supply and the black-tipped white lead is connected to                                    the

negative terminal.                  The main dc power supply is a 500 V,                  300 mA

constant              current        power        supply    (0.1%     current      regulation

preferred)        .     Because most power supplies cannot react fast enough

to maintain a constant arc, a ballast resistor (1000 0,                                100 W)    is

recommended             in    the positive lead from the power supply                    to     the


                                                 E-2


lamp    anode      (red-tipped        white      lead)   .       A    current           measuring
instrument        is    connected in series with the cathode of the                              lamp

(black-tipped white lead) and the negative or ground side of                                      the

main power supply.

        In order to start the lamp, the filament is first heated for

10-60     seconds at 10 V.            The 500 V is then applied to the lamp                         -


striking the arc.            If the lamp is of the type L 1128                      (issued        by

NBS prior to 1986),           the heater supply should then be turned off.

If the lamp is of the type L 1627, then the heater voltage should

be     reduced     to     7.0 ± 0.5 V and left on            .       The    lamp        should     be

allowed     to     stabilize       for    15 to 20           minutes       before         spectral

irradiance measurement are made.                   If the lamp is turned off,                      it

should be allowed to cool back to room temperature (25°C)                                   before

restarting.

        The lamp should be operated in a relatively open region that

allows for normal air circulation.                      A confined region, such as                  a

lamp     housing,       may change the cooling patterns and hence the gas

pressure     of the arc.           This in turn will affect the                     calibration

(flux output)          of the lamp.      The same precaution applies to forced

air     cooling        of the lamp.       Ozone production within                   a     confined

region could also be a problem.                   One can check for the                   presence

of ozone by fanning the air in front of the lamp and observing if

the      measured         output    at    2 50     nm        increases.             Temperature

coefficients are not measured for individual lamps.                                However,        it

has been observed that for lamps of this type,                             changes of a           few

degrees     from        room temperature (25°C) introduce changes                          in     the

flux output of less than 1%.



                                         E-3


D.   Uncertainty
           The     uncertainty              of the quartz -halogen spectral                  irradiance
standards              [1]     and the vacuum             ultraviolet           spectral     irradiance
scale        [2,3] have been documented in the references                                  cited.        The

uncertainty              of        the    transfer        measurements          described      here       is

dominated by the variability of the test deuterium lamps.                                           About
half        of the tested deuterium lamps exhibit a standard                                  deviation

of     a     single measurement of about 1% at                            all     wavelengths.           The

other       half are more variable,                       with the worst having a              standard

deviation of a single measurement of 5% with some indication of a
bistable           behavior.               In    order     to     allow     for     the     worst     case

situation,             the         uncertainty of the transfer calibration is taken

to     be        4.5% (three times the standard deviation of the                               mean       of

four        measurements                 on a lamp having a standard                deviation       of     a

single           measurement                of    5%) .         Table     E-l     summarizes        these

uncertainties

           Occasionally deuterium lamps have been observed to shift                                       by

as much as 25% after storage for two to three months.                                         Therefore

it     is        strongly           recommended that deuterium                   lamp     standards       be

compared           to a modified type FEL quartz-halogen standard over the

spectral           range 250 nm to               3 00   nm each time the deuterium lamp                   is

used.            The     interchangeability                of these standards              (same    base,

orientation,                 and     calibration distance) makes it                     convenient        to

perform such a comparison.




                                                   E-4


       Although     deuterium    lamps    ocassionally   exhibit     bistable

behavior    and/or      discrete shifts in the absolute level of        their

output,    the     relative spectral distribution of their output           has

remained constant to about 1%.            It has been estimated [2,3] that

the uncertainty in the relative spectral irradiance            distribution

(the    ratio of the spectral irradiance at any two wavelengths              in

the    region     200   nm   to 350 nm)   is 1% plus 0.02%   times    the    nm

difference between the two wavelengths.




                                   E-5


                                        References


1.   Walker, J. H.   ,   Saunders, R.          D. ,   Jackson, J. K.       ,   and McSparron,

D.    A.,   Spectral      Irradiance           Calibrations at NBS,              NBS      Special

Publication 250-20 (This document)

2.    Klose, J. Z., and Bridges, J. M.                  ,    Radiometric Calibrations of
Portable      Sources      in     the    Vacuum             Ultraviolet,       NBS        Special

Publication 250-3.
3.    Saunders,   R.      D. ,    Ott,     W.    R. ,       and Bridges, J. M.       ,   Spectral

Irradiance     Standard          for the Ultraviolet:              the     Deuterium        Lamp,

Appl.Opt. 17, pp. 593-600, Feb. 15, 1978.




                                         E-6


                              Table E-l

              Deuterium Lamp Uncertainty Estimates    (3a)

                                                Wavelength

                                200 nm    210 nm       250 nm   350 nm

Vacuum Ultraviolet                  6%     6%
    Scale
                 *
Quartz-Halogen                                          1.5%     1.1%
E^  Scale

Transfer Calibration            4.5%      4.5%          4.5%     4.5%
of a Test Lamp

Total Uncertainty               7.5%      7.5%           5%       5%
(Quadrature Combination)

*
    Values taken from Table IV, in the main document.




                              E-7


               3 cm




  9.5 cm




              2.25 cm




figure E-1   DEUTERIUM LAMP STANDARD




               E-8


E-9




APPENDIX F
SPECTRAL IRRADIANCE

DEUTERIUM LAMP
REPORT OF CALIBRATION




                               U.S. DEPARTMENT OF COMMERCE
                                 NATIONAL BUREAU Of STANDARDS

                                   Gaithersburg, MD 20899



                              REPORT OF CALIBRATION
                                         of
                            One Deuterium Lamp Standard of
                                 Spectral Irradiance

                                      Supplied to:




      (See your purchase order No.                     dated

1 .    Material
     One deuterium lamp potted in a black anodized medium bipost
base has been supplied by the National Bureau of Standards for
this calibration.   The lamp designation RA-000 is painted on the
ceramic insulator located on the side of the lamp anode shield.

2 .    Calibration

     The lamp was calibrated using the equipment and procedures
described in Appendix E of the enclosed NBS Special Publication
250-20, "Spectral Irradiance Calibrations at NBS", Walker, J. H.
Saunders,  R.  D.   Jackson, J. K.
                        ,           and McSparron, D. A., (1987).
                                               ,

Note particularly paragraph C of this appendix which describes
the orientation and operation of a test lamp.

3 .    Results

     The results of this test are given in the attached Table 1.
See  also paragraph D of Appendix E for a discussion of the
uncertainty of the reported values.
Prepared by:                                       Approved by:


John K. Jackson                                    Donald A. McSparron
Radiometric Physics Division                       Radiometric Physics Division
Center for Radiation Research                      Center for Radiation Research



NBS Test No.     :   534/
Date                                                                 Page   1   of   2


REPORT OF CALIBRATION




                                TABLE      1




                                   3
     Spectral Irradiance (W/cm    at 50.0 cm from Lamp RA-000 for
                                       )

a  current of 3 00 mA dc when operated as described in paragraph C
in Appendix E of the enclosed NBS Special Publication 250-20.




                   Wavelength                  Lamp No. RA-000
                                                           3
                      (nm)                         (W/cm       )




                       200                          0.490
                       210                          0.470
                       220                          0.450
                       230                          0. 420

                       240                          0.390
                       250                          0.330
                       260                          0.280
                       270                          0.240

                       280                          0.200
                       290                          0. 170
                       300                          0.150
                       310                          0. 130

                       320                          0. 110
                       330                          0. 100
                       340                          0. 080
                       350                          0. 070




NBS Test No.   :    534/
Date:                                                              Page   2   of   2


NBS-114A (rev. 2-ao)
           U.S.   DEPT. OF COMM.         1.    PUBLICATION OR          2.   Performing Organ. Report No.        3.   Publication Date
                                               REPORT NO.
      BIBLIOGRAPHIC DATA
   SHEET (See instructions)                   NBS/SP-250/20                                                          SeDtember 1987
4. TITLE AND SUBTITLE
            NBS Measurement Services:
            Spectral Irradiance Calibrations



5.    AUTHOR(S)
      J. H. Walker, R. D. Saunders, J. K. Jackson, D. A. McSparron
6.    PERFORMING ORGANIZATION (If joint or other than NBS, see instructions)                               7.    Contract/Grant No.

      NATIONAL BUREAU OF STANDARDS
      DEPARTMENT OF COMMERCE                                                                               8.    Type of Report & Period Covered
      Gaithersburg, MD 20899
                                                                                                                     Final
9.    SPONSORING ORGANIZATION NAME AND COMPLETE ADDRESS (Street. City, State, ZIP)


            SAME


10.   SUPPLEMENTARY NOTES


      Library of Congress Catalog Card Number:                              87-619862
            "1    Document describes a computer program; SF-185, FIPS Software Summary, is attached.
11.   ABSTRACT (A 200-word or less factual summary of most significant information.            If   document includes a significant
      bibliography or literature survey, mention        it   here)

      This report describes the measurement methods and instrumentation used in realization
      and transfer of the NBS scale of spectral irradiance.  The basic measurement equation
      for the irradiance realization is derived.  The spectral responsivity function,
      linearity of response, and "size of source effect" of the spectroradiometer are
      described.  The analysis of sources of error and estimates of uncertainty are
      described.  The assigned uncertainties (3-sigma level) in spectral irradiance range
      from 2.2% at 250 nm to 1.0% at 654.6 nm to 6.5% at 2400 nm.




12.    KEY WORDS (Six to twelve entries; alphabetical order; capitalize only proper names; and separate key words by semicolons)
      blackbody;     calibrations;          radiometry;         response linearity:
      slit-scattering function;                       spectral irradiance;            standards
13. AVAILABILITY                                                                                                             14.   NO. OF
                                                                                                                                   PRINTED PAGES
       |    y\ Unlimited

       |     |
                                     Do Not Release to NTIS
                  For Official Distribution.                                                                                          102

       ^
       r~] Order From Superintendent of Documents, U.S. Government Printing Office, Washington, D.C.
                  20402.                                                                                                     15. Price


       |     |
                  Order From National Technical Information Service (NTIS), Springfield, VA.   22161


                                                                                                                                   USCOMM-DC 6043-P80








                            PUBLICATIONS IN THE SP 250 SERIES ON NBS MEASUREMENT SERVICES




SP 250-1     Spectral Radiance Calibrations                     SP 250-14   Activation Foil Irradiation by Reactor Cavity

             J.   H. Walker, R. D. Saunders, and                            Fission Sources

             A. T. Hattenburg                                               G. P. Lamaze and J. A. Grundl



SP 250-2     Far Ultraviolet Detector Standards                 SP 250-15   Photometric Calibrations
             L. R.   Canfield and N. Swanson                                R. L. Booker and D. A. McSparron



SP 250-3     Radiometric Standards in the Vacuum                SP 250-16   Calibration of X-Ray and Gamma-Ray

             Ultraviolet                                                    Measuring Instruments
             J. Z.   Klose and J. M. Bridges                                P. J. Lamperti, T. P. Loftus, and R.   Loevinger



SP 250-4     Fricke Dosimetry in High-Energy                    SP 250-17 The NBS Photodetector Spectral Response
             Electron Beams                                                 Calibration Transfer Program

             C. G. Soares, E. L. Bright, and M. Ehrlich                     E. F. Zalewski




SP 250-5     Alpha-Particle Calibrations                        SP 250-18   Neutron Source Strength Calibrations
             J.   M. R. Hutchinson                                          E. D. McGarry and E. W. Boswell




SP 250-6     Regular Spectral Transmittance                     SP 250-19   Calibration of Gamma-Ray-Emitting

             K.   L Eckerle, J. J. Hsia, K. D. Mielenz,                     Brachytherapy Sources
             and V. R. Weidner                                              J. T. Weaver, T. P.   Loftus, and R. Loevinger



SP 250-7     Radiance Temperature Calibrations                  SP 250-20   Spectral Irradiance Calibrations
             W. R. Waters, J. H. Walker, and                                J. H. Walker, R. D. Saunders, J. K. Jackson,

             A. T. Hattenburg                                               and D. A. McSparron


SP 250-8     Spectral Reflectance                               SP 250-21   Calibration of Beta-Partide

             V. R. Weidner and J. J. Hsia                                   Radiation Instrumentation
                                                                            M. Ehrlich, J. S. Pruitt, and C. G. Soares

SP 250-9     Calibration of Beta-Particle-Emitting

             Ophthalmic Applicators                             SP 250-22   Platinum Resistance Thermometer
             J. S. Pruitt                                                   Calibrations

                                                                            B. W. Mangum

SP 250-10    Radioactivity Calibrations with the "4ir"

             Gamma Ionization Chamber, and Other                SP 250-23   Liquid-in-Glass Thermometer

             Radioactivity Calibration Capabilities                         Calibration Service

             J.   M. Calhoun                                                J. A. Wise




SP 250-1 1   Dosimetry for High-Dose Applications               SP 250-24 Standard Cell Calibrations
             J.   C. Humphreys, D. Hocken, and                              B. Field

             W. L. McLaughlin
                                                                SP 250-25   Calibration Service for Inductive

SP 250-12 Neutron Personnel Dosimetry                                       Voltage Dividers
             R. B. Schwartz                                                 A. O. McCoubrey



SP 250-13    Activation Foil Irradiation with Californium

             Fission Sources

             G. P. Lamaze and J. A. Grundl


U.S. Department of Commerce
National Bureau of Standards
Gaithersburg, MD 20899

Official   Business
Penalty for Private Use $300



```



## Source: NIST Special Publication 250-41 Spectroradiometric Detector Measurements

```text
 NAT'L INST   OF STAND & TECH




                                PU8UCATI0N8
A111D7 0S12ED

                                        NIST Special Publication 250-41 (2008)


                                       Spectroradiometric Detector
                                 Measurements:
        Ultraviolet, Visible, and Near-Infrared
                                      Detectors for Spectral Power

                                                                                              Thomas C. Larason
                                                                                              Jeanne M. Houston




                    I   ^1 ^H^^ I   National Institute of Standards and Technology •   U.S.   Department of Commerce




          NIST Special Publication 250-41 (2008)


          Spectroradiometric Detector
                         Measurements:
Ultraviolet, Visible, and Near-Infrared
         Detectors for Spectral Power

                                                       Thomas C. Larason
                                                       Jeanne M. Houston
                                             Optical Technology Division
                                                       Physics Laboratory
                          National Institute of Standards and Technology
                                           Gaithersburg   MD 20899-8441




                      Supersedes NIST Special Publication 250-41 (1998)




                                                    Revised October 2008




                                           U.S. Department of Commerce
                                              Carlos M. Gutierrez, Secretaiy


                              National Institute of Standards and Technology
                                         Patrick Gallagher, Depiit}- Director


              Certain commercial entities, equipment, or materials may be identified in this
    document in order to describe an experimental procedure or concept adequately. Such
             identification is not intended to imply recommendation or endorsement by the
       National Institute of Standards and Technology, nor is it intended to imply that the
        entities, materials, or equipment are necessarily the best available for the purpose.




National Institute of Standards and Technology Special Publication 250-41
  Natl. Inst. Stand. Technol. Spec. Publ. 250-41, 119 pages (October 2008)
                                                                     CODEN: NSPUE2




                               ii


Preface

The calibration and related measurement services of the National Institute of Standards and
Technology (NIST) are intended to assist the makers and users of precision measuring
instruments in achieving the highest possible levels of accuracy, quality, and productivity. NIST
offers over 300 different calibrations, special tests, and measurement assurance services. These
services allow customers to directly link their measurement systems to measurement systems and
standards maintained by NIST.          NIST offers these services to the public and private
organizations alike.     They are described in NIST Special Publication (SP) 250, NIST Calibration
Services Users Guide.


The Users Guide is supplemented by a number of Special Publications (designated as the
"SP 250 Series") that provide detailed descriptions of the important features of specific NIST
calibration services.     These documents provide a description of the: (1) specifications for the
services; (2) design philosophy and theory; (3) NIST measurement system; (4) NIST operational
procedures; (5) assessment of the measurement uncertainty including random and systematic
errors and an error budget; and (6) internal quality control procedures used by NIST. These
documents will present more detail than can be given in NIST calibration reports, or than is
generally allowed in articles in scientific journals. In the past, NIST has published such
information in a variety of ways. This series will make this type of information more readily
available to the user.


This document, SP 250-41 (2008), NIST Measurement Services: Spectroradiometric Detector
Measurements, is a revision of SP250-41 (1998). It covers the calibration and special test of
spectral radiant power responsivity for photodetectors from 200 nm to 1800 nm (Ser\'ice ID
numbers 39071S - 39081S in SP 250, NIST Calibration Services Users Guide). Inquiries
concerning the technical content of this document or the specifications for these services should
be directed to the authors or to one of the technical contacts cited.

NIST welcomes suggestions on how publications such as this might be made more useful.
Suggestions are also welcome concerning the need for new calibration services, special tests, and
measurement assurance programs.




Belinda L. Collins                                 Katharine B. Gebbie
Director                                           Director
Technology Services                                Physics Laboratory




                                                  iii


Abstract and Key Words

The National Institute of Standards and Technology supplies calibrated photodiode standards
and special tests of photodetectors for spectral radiant power responsivity for the wavelengths
from 200 nm to 1 800 nm. The scale of spectral radiant power responsivity is based solely on
detector measurements traceable to the Primary Optical Watt Radiometer (POWR), the reference
absolute cryogenic radiometer maintained by the National Institute of Standards and
Technology's Optical Technology Division. Solid-state transfer standard detectors are used to
transfer the optical power unit, the optical watt, from this cryogenic radiometer to working
standard detectors used in monochromator-based facilities where routine measurements are
performed. A description of current measurement services is given along with the procedures,
equipment, and techniques used to perform these calibrations. Detailed estimates and procedures
for determining the uncertainties of the reported values are also presented.




Key Words: calibration; detector; measurement; photodiode; photodetector; power responsivity;
quantum efficiency; radiometry; spectral; standard; uncertainty




                                               IV


                                                                                               0
                                                                                               7
                                                                                               5




                                                  Table of Contents

1.       INTRODUCTION                                                                          1



2.       NIST SPEC TRORADIOMETRIC DETECTOR MEASUREMENT SERVICE                                 4

2. 1                 Description of Measurement Services                                       4
2.2                  Measurement Limitations                                                   7
2.3                  How to Order Calibrations                                                 8
2.4                  Technical Contacts                                                        9

3.       MEASUREMENT THEORY                                                                1


3 1
  .                  Measurement Equation                                                  10
      3.1.1            Approximations                                                      13
3.2                  Substitution Method                                                   1


      3.2. 1           General Substitution Method                                         15
      3.2.2            Photodetector Substitution                                          16
      3.2.3            Substitution Method with Monitor                                    1


      3.2.4            Measurement Equation Applied to the SCFs                            1



4.       EQUIPMENT DESCRIPTION                                                             20

4. 1                 Visible to Near-Infrared Spectral Comparator Facility (Vis/NIR SCF)   20
      4. 1   .   1     Vis/NIR Source and Input Optics                                     21
      4. 1 .2          Vis/NIR Monochromator                                               22
      4. 1 .3          Vis/NIR Shutter and Output Optics                                   22
      4. 1 .4          Vis/NIR Translation Stages - Detector Positioning                   22
      4. 1 .5          Vis/NIR Working Standards                                           22
      4. 1 .6          Beam Splitter and Monitor Detector                                  23
      4. 1 .7          Alignment Lasers                                                    23
      4.1.8            Enclosure                                                           23
4.2                  Ultraviolet Spectral Comparator (UV SCF)                              23
      4.2. 1           UV Source and Input Optics                                          24
      4.2.2            UV Monochromator                                                    25
      4.2.3            UV Shutter and Output Optics                                        25
      4.2.4            UV Translation Stages Detector Positioning
                                              -                                            25
      4.2.5            UV Working Standards                                                25
      4.2.6            Beam Splitter and Monitor Detector                                  26
      4.2.7            Alignment Lasers                                                    26
      4.2.8            Enclosure                                                           26
4.3                  Electronics                                                           26
      4.3.1            Electronics - Signal Measurement                                    26
      4.3.2            Electronics - Auxiliary Equipment                                   28

5.       SPECTRAL POWER RESPONSIVITY SCALE REALIZATION                                     29

5.1                  The Spectral Power Responsivity Scale Measurement Chain               29
5.2                  Cryogenic Radiometry                                                  30
5.3                  Calibration of Transfer Standards with a Cryogenic Radiometer         32
5.4                  Calibration of the Working Standards                                  35




                                                            V


     5.4. 1           Calibration of the Visible Si Working Standards (Vis WS)           36
     5.4.2            Calibration of the Ultraviolet Working Standards (UV WS)           37
     5.4.3            Calibration of the Near-IR InGaAs Working Standards (IGA WS)       38

6.      CALIBRATION PROCEDURES AND COMPUTER AUTOMATION                                   40

6.1                 Spectral Radiant Power Responsivity                                  40
     6. 1   .   1     Calibration Procedures                                             40
     6. 1 .2          Quantum Efficiency                                                 42
6.2                 Spatial Uniformity                                                   43
     6.2. 1           Measurement Method and Calibration Procedure                       44
     6.2.2            Limitations                                                        46
6.3        Computer Automation                                                           47
     6.3. 1  Computer Automated Equipment                                            ,   47
     6.3.2   Computer Calibration Programs                                               49

7.      UNCERTAINTY EVALUATION                                                           51

7.1                 Uncertainty Calculation from the Measurement Equation                51
7.2                 Uncertainty Components in Test Detector Calibration                  53
     7.2. 1           Wavelength Uncertainty of the Monochromator                        54
     7.2.2            Effect of Bandpass                                                 54
     7.2.3            Ambient Temperature                                                56
     7.2.4            Long-term Stability                                                56
     7.2.5            Measurement Reproducibility                                        57
     7.2.6            DVM Uncertainty                                                    57
     7.2.7            Spectral Stray-light                                               57
     7.2.8            Other Components                                                   58
7.3                 Transfer from Cryogenic Radiometer to Working Standards              59
     7.3.1            Visible Silicon Working Standards (Vis WS) Uncertainty             59
     7.3.2            Near-Infrared InGaAs Working Standards (IGA WS) Uncertainty        61
     7.3.3            Ultraviolet Silicon Working Standards (UV WS) Uncertainty          63
7.4                 Transfer from Working Standards to Customer Detectors                65
     7.4. 1           UV Silicon Customer Detector Example Uncertainty                   67
     7.4.2            Visible Silicon Customer Detector Example Uncertainty              68
     7.4.3            Near-Infrared Customer Detector Example Uncertainties              70
     7.4.4            Filtered Detector Example Uncertainty (Photometer)                 76
7.5                 Spatial Uniformity Measurement Uncertainty                           78

8.      QUALITY SYSTEM                                                                   79

8.1                 Control Charts                                                       79
8.2                 Interlaboratory Comparisons                                          80
     8.2.1            CCPR K2.a (NIR) 900 nm to 1650 nm                                  81
     8.2.2            CCPR K2.b (Visible) 400 nm to 950 nm                               81
     8.2.3            CCPR K2.C (UV) 200 nm to 450 nm                                    82
8.3          Changes in the Spectral Power Responsivity Scale                            82
      8.3. 1   UV Scale (200 nm to 500 nm)                                               82
      8.3.2           Visible Scale (350 nm to 1 100 nm)                                 83
      8.3.3           NIR Scale (700 nm to 1800 nm)                                      84




                                                           vi


9.    CHARACTERISTICS OF PHOTODIODES AVAILABLE FROM NIST    85

9.1    HamamatsuS1337-1010BQ                                85
9.2    Hamamatsu S2281                                      87
9.3    OSI Optoelectronic UV-100                            87
9.4    Detector Mounting Fixture Mechanical Drawings        89

10.    FUTURE WORK                                          91


11.    ACKNOWLEDGMENTS                                      92

12.    REFERENCES                                           93

APPENDIX A: SAMPLE CALIBRATION REPORT                      A-1

APPENDIX B: BIBLIOGRAPHY                                   B-1




                                           vii


                                                                                                     5




                                            LIST OF FIGURES

Figure 2.1. The expanded uncertainties (k = 2) for spectral power responsivity measurements....
Figure 3.1. The geometry for detector spectral power responsivity measurements                      11

Figure 3.2. Block diagram of photodetector substitution method                                      16
Figure 3.3. Block diagram of photodetector substitution method with monitor                         17

Figure 4. 1   .   Visible to Near-Infrared Spectral Comparator Facility (Vis/NIR SCF)               20
Figure 4.2. The spectral power typically incident on the detectors                                  21

Figure 4.3. Ultraviolet Spectral Comparator Facility (UV SCF)                                       24
Figure 4.4. Electronic block diagram of the Vis/NIR SCF                                             27
Figure 4.5.       NIST SCF precision transimpedance (I/V) amplifier circuit                         27
Figure 5.1. Calibration chain for the spectral power responsivity measurements                      29
Figure 5.2. The construction of the NIST Primary Optical Watt Radiometer (POWR)                     31
Figure 5.3. The NIST L-1 ACR used in Spectral Irradiance and Radiance Responsivity
                   Calibrations using Uniform Sources (SIRCUS)                                      31
Figure 5.4. Comparison of        POWR and the L-1 ACR measurements                                  32
Figure 5.5. Trap detector arrangement of photodiodes                                                33
Figure 5.6. Optical configuration for the SIRCUS facility                                           34
Figure 5.7. SIRCUS laser wavelengths used to calibrate the transfer standards                       35
Figure 5.8. The calibration chain for the visible working standards (Vis WS)                        36
Figure 5.9. The calibration chain for the ultraviolet working standards (UV WS)                     37
Figure 5.10. The calibration chain for the InGaAs working standards (IGA WS)                        38
Figure 5.11. The 1999 calibration chain for the InGaAs working standards (IGA WS)                   39
Figure 6.1. Typical signals from Hamamatsu SI 337 and monitor photodiodes                        41
Figure 6.2. Spectral responsivities of typical Si, InGaAs, and Ge photodiodes                    42
Figure 6.3.       Quantum efficiencies of typical Si, InGaAs, and Ge photodiodes                43
Figure 6.4. Spatial uniformities of typical Hamamatsu SI 337 and S2281 photodiodes               45
Figure 6.5. Spatial uniformities of typical OSI Optoelectronics UV-100 and         EG&G Judson Ge
                   photodiodes                                                                  46
Figure 6.6. Vis/NIR SCF computer control block diagram                                          48
Figure 7. 1   .   Error due to effect of bandpass for   UV photodiode                               55
Figure 7.2. Visible WS uncertainty                                                               61

Figure 7.3. Near-Infrared IGA WS uncertainty                                                     63
Figure 7.4. Ultraviolet WS uncertainty                                                          64
Figure 7.5.       Combined uncertainties for spectral power responsivity working standards       66
Figure 7.6. Example customer         UV Si photodiode uncertainty.....                          68
Figure 7.7. Example customer Si photodiode uncertainty                                           70
Figure 7.8. Example customer InGaAs photodiode uncertainty                                       73
Figure 7.9. Example customer TE cooled Ge photodiode uncertainty                                75




                                                        viii


Figure 7.10. Example customer photometer uncertainty                                             77
Figure 8.1. Control chart example for a NIST Visible Working Standard (Vis WS)                   80
Figure 8.2.   NIST difference from KCRV in CCPR K2.b (Visible) Key Comparison                    81
Figure 8.3. Change in the    UV spectral power responsivity scale (UV WS) from 2001 to 2005
                and expanded uncertainty (k=2)                                                   82
Figure 8.4. Change in the visible spectral power responsivity scale (Vis WS) from 2005 to 2006
                and expanded uncertainties (k = 2)                                               83
Figure 8.5. Change in the NIR spectral power responsivity scale (IGA WS) from 1999 to 2006
                and expanded uncertainties (k=2)                                                 84
Figure 8.6. Change in the NIR spectral power responsivity scale (Ge WS) from 1996 to 1999
                and expanded uncertainties (k = 2)                                               84
Figure 9.1. Temperature coefficient of sihcon Hamamatsu SI 226 and SI 337 photodiodes            86
Figure 9.2. Linearity of Hamamatsu S1337-1010BQ at 633 nm                                        86
Figure 9.3. Linearity of UDT Sensors UVlOO at 442 nm                                             88
Figure 9.4. Responsivity dependence on bias voltage of UDT Sensors UVlOO at 442 rmi              88
Figure 9.5. Mechanical diagram of OSI Optoelectronics UV-lOO and Hamamatsu S2281
                mounting fixture                                                                 89
Figure 9.6. Photograph of a sample NIST issued photodiode in mounting fixture, cap, and
                wooden storage box                                                               90



                                         LIST OF TABLES

Table 2.1.    NIST spectroradiometric detector measurement services                               4
Table 2.2.    NIST spectral power responsivity relative expanded (k = 2) uncertainties for typical
                UV, visible, and NIR photodiodes                                                   5

Table 7.1 Uncertainty components in photodetector calibration                                    53
Table 7.2. Visible working standard uncertainty (transfer from Vis Trap and Ge TS)               60
Table 7.3. Near-Infrared InGaAs working standard uncertainty (transfer from Vis WS, IGA TS,
                and pyroelectric detector)                                                       62
Table 7.4.    UV working standard uncertainty (transfer from UV TS and Vis Trap)                 64
Table 7.5 Relative combined standard uncertainties for NIST spectral power responsivity
                working standards for the UV, visible, and NIR spectral regions                  66
Table 7.6. Example uncertainty for customer OSI Optoelectronics UV-100 silicon photodiode 67
Table 7.7. Example uncertainty for customer Hamamatsu S1337-1010BQ or S2281 sihcon
                photodiode                                                                       69
Table 7.8. Example uncertainty for customer InGaAs photodiode                                    72
Table 7.9. Example uncertainty for customer TE cooled Ge photodiode                              74
Table 7.10. Example uncertainty for customer photometer                                          76
Table 7.11. Photodetector spatial uniformity measurement repeatability uncertainty               78




                                                  ix




1.       Introduction

This  document describes the National Institute of Standards and Technology (NIST)
Measurement Service for spectral radiant power responsivity in the ultraviolet (UV), visible, and
near-infrared (NIR) spectral regions (200 nm to 1800 nm). This Measurement Service provides
calibrated     silicon   photodiodes    (200 nm   to       llOOnm)   and   calibrated   customer-supplied
photodetectors in the 200 nm to 1800 nm spectral region.               This document supersedes     NIST
Special Publication 250-41 (1998), "Detector Measurements: Part I - Ultraviolet Detectors and
Part II - Visible to Near-Infrared Detectors."


The theory, measurement system, operation, and transfer standards of the Spectroradiometric
Detector Measurement Service are described in this publication. The traceability of the spectral
radiant power responsivity scale to the NIST reference absolute cryogenic radiometer and
detailed uncertainty estimates are discussed. Also presented are the spectral radiant power
responsivity measurement services provided by NIST and the quality system that complies with
ISO/IEC 17025 [1].

The material presented        in this   document describes     the   equipment and procedures for the
Spectroradiometric Detector Measurement Service as they exist at the time of publication.          NIST
is   continually evaluating and improving the equipment, procedures, and services it offers.         The
discussions in this document will be primarily directed at the procedures developed to measure
the spectral radiant power responsivity of photodiodes supplied    by NIST to customers. The
procedures for characterizing customer supplied detectors are based on the procedures developed
for the NIST-fumished devices.


         Note: This document follows the NIST policy of using the International System of
         Units (SI). Only units of the SI and those units recognized for use with the SI are
         used.   Equivalent values in other units may be given in parentheses following the
         SI values.      The mechanical drawings in Sec. 9.4 were originally prepared in
         English units and are presented without converting the values shown to SI units.

Background

Many radiometric, photometric, and colorimetric applications require the determination of the
spectral radiant power responsivity of photodetectors.  The spectral radiant power responsivity is
the ratio    of the signal from the photodetector (amperes or volts) to the spectral radiant flux
(watts) incident on the photodetector.  The spectral radiant power responsivity is often referred
to as spectral   power responsivity or simply, spectral responsivity. Calibration of the spectral
power responsivity of photodetectors has been a service provided by the Optical Technology
Division and its predecessors for over 30 years.

Various techniques have been employed to determine photodetector spectral power responsivity
[2, 3]. In the late 1970's a room-temperature electrical substitution radiometer (ESR), also
known as an electrically calibrated radiometer (ECR), was used in conjunction with lasers [4. 5]




                                                       1


as the detector scale base.     Relative uncertainties were reported on the order of 1              % to 3 %' over
the spectral range from 390      nm to 11 00 nm [6].

           Note:   This   document conforms,          to   the   ISO Guide      to   the   Expression of
           Uncertainty in Measurement [7], and follows the NIST policy [8-10] to use an
           expanded uncertainty with k=2 for the results of calibrations. Also, note that
           uncertainty   components are listed as standard uncertainties and expanded
           uncertainty is used for the final results of calibrations.


A major advance came in the early 1980's with the silicon photodiode self-calibration techniques
[11, 12] and the subsequent introduction of 100            % quantum efficient (QE) photodiodes [13] and
                                              These photodiodes were used in the development
their use as the basis for detector calibrations.
of the United Detector Technologies (UDT) QED-2002 trap detector, which is a light-trapping
device, constructed of three, windowless, UV inversion-layer silicon photodiodes.          The
QED-200 had a limited spectral range (usually 400 nm to 750 nm) where it operated with 100                           %
QE, and suffered from limited dynamic range due to the relatively high reverse-bias voltage
used. The spectral power responsivity was transferred to customers at this time by the Detector
Response Transfer and Intercomparison Program (DRTIP). Customers would rent a radiometer
from NIST and transfer the detector scale to their working standard(s). The scale relative
uncertainty ranged from 0.6       %
                             to 4 %' over the spectral range from 250 nm to 1 100 nm [14].


A second generation trap detector (very similar to the then commercially available Graseby
Optronics QED-150^) was later used as the basis for the         NIST spectral radiant power
responsivity scale [15]. Both second generation trap detectors are constructed with a different
type of silicon photodiode (Hamamatsu SI 337- 10 10). They do not have 100     QE, but the QE   %
could be measured with the QED-200, and extrapolated with high accuracy over a large spectral
range from 400 nm to 900 nm [16]. Relative uncertainties were reported on the order of 0.2   to                  %
0.7%' over the spectral range from 250 nm to llOOnm (between 200 nm and 250 nm, the
relative uncertainty was reported as 3.5 %i)- The next advance came in the late 1980's when
cryogenic ESRs were reported with improved uncertainties over the 1 00                     %
                                                                            QE detector-based
measurements [17-19]. The use of cryogenic ESRs in detector-based radiometry is discussed in
Refs. [20,21].


In the 1990's NIST improved and expanded the spectral responsivity measurements it provided
to its customers. The most significant change was to base the measurements on the NIST High
Accuracy Cryogenic Radiometer [22]. At the time, the HACR was the U.S. primary standard for
optical power. Today, a second generation reference cryogenic radiometer, the Primary Optical




'Expanded uncertainty with k = 2, converted from the originally stated uncertainty         in   "3 standard deviation
estimate" or "3a" used by NBS at the time.

^Certain commercial equipment, instruments, or materials are identified in this paper to foster understanding.   Such
             does not imply recommendation or endorsement by the National Institute of Standards and
identification
Technology, nor does it imply that the materials or equipment identified are necessarily the best available for the
purpose.

^The QED 200 was originally manufactured by UDT Instruments; a part of United Detector Technology. UDT
Instruments was sold and became Graseby Optronics in Orlando, FL. UDT Instruments is now a part of Belfort
Instruments with headquarters in San Diego, CA ( http:/7www. udlinstrumenis.com/).




                                                           2


Watt Radiometer (POWR), is the U.S. primary standard for optical power [23]. The spectral
responsivity scale [24]  is transferred by various detectors, including second generation silicon

photodiode trap detectors, to working standards used with the NIST Visible to Near-Infrared [25]
and Ultraviolet Spectral Comparator Facilities (hereafter referred to as the Vis/NIR SCF and UV
SCF respectively in this document) where the Spectroradiometric Detector Calibration Service
measurements are performed. The next generation trap detectors, sometimes referred to as
"tuimel-trap" detectors, [26] have external quantum efficiencies (EQE) (equal to Internal QE
times its reflection loss, defined to be  1  -reflectance) equal to 0.998 within 0.1 %   between
500 nm and 900 nm [27].




                                                3


                                       )




2.             NIST Spectroradiometric Detector Measurement Service
This section describes the photodetector caHbrations and measurements offered by the Optical
Technology Division. A complete listing of the calibration services offered by NIST can be
found in the NIST Calibration Services Users Guide NIST Special Publication 250 (NIST SP
250) on the NIST Calibration Services web page:

http://ts.nist.gov/calibrations                 .




The NIST Calibration Fee Schedule (SP 250 Appendix Fee Schedule) lists the current cost for all
NIST calibration services. The Fee Schedule is typically updated in January and can be found
on the above web page.

2.1            Description of Measurement Services

There are two types of measurement services provided by NIST: Fixed Services and Special
Tests.  Fixed services (Service ID numbers ending in the letter C) have fixed measurement
conditions and NIST issues a calibration report to the customer.  Special tests (Service ID
numbers ending in the letter S) have no fixed measurement conditions; these services are for
unique customer-supplied test items.

The present spectral range for photodetector power responsivity measurements is from 200 nm to
1800 nm. Table 2.1 hsts the services offered along with typical measurement ranges and the
typical uncertainties of customer-supplied devices.                                        All services listed are provided routinely.
The relative expanded uncertainties of the Spectroradiometric Detector Measurement Service are
listed in Table 2.2 and plotted in Fig. 2.1.                           See Sec. 7 for a detailed uncertainty explanation.

               Table 2.1. NIST spectroradiometric detector measurement services
 Service ID                                                                                                               Relative expanded
                                                    Item of test                                      Range
     number                                                                                                               uncertainty (k = 2)


  3907 IC         Ultraviolet Silicon Photodiodes (OSI Optoelectronics UV-100)                   200 nm to 500 nm           0.3   % to 4 %
                  Retest of Ultraviolet Silicon Photodiodes (UDT Sensors UVlOO
  39072C
                  or OSI Optoelectronics UV-100)
                                                                                                 200 nm to 500 nm           0.3   % to 4 %
                  Visible to Near-Infrared Silicon Photodiodes
  39073C
                  (Hamamatsu S228 1
                                                                                                350 nm to 1100 nm           0.2   % to 3 %
                  Retest   of   Visible    to   Near-Infrared      Silicon   Photodiodes
  39074C
                  (Hamamatsu S1337-1010BQ orS2281)
                                                                                                350nmto 1100 nm             0.2   % to 3 %

     39075S       Special Tests of Near- Infrared Photodiodes                                   700 nm to 1 800 nm         0.5   % to 4.6 %t

  39077C          UV to Near-Infrared Silicon Photodiodes (Hamamatsu S228I)                     200 nm to 1100 nm           0.2   % to 4 %
                  Recalibration   of   UV to Near-Infrared Silicon Photodiodes
     39078C
                  (Hamamatsu S1337-1010BQ or S2281)
                                                                                                200 nm to llOOnm            0.2   % to 4 %

     39080S       Special Tests of Radiometric Detectors                                        200 nm to 1800 nm          0.2% to 13%^

     3908 IS      Special Tests of Photodetector Responsivity Spatial Uniformity                200 nm to   1   800 nm   0.0024   % to 0.05 %^
'Depends on photodetector and signal level.




                                                                               4


             Table 2.2. NIST spectral power responsivity relative expanded ik = 2)
                         uncertainties for typical UV, visible, and NIR photodiodes.

                                   Wavelength                   R-Clativc cxpa-iidcd unccrttiinly (A' - 2             r%i
                                                                                                                   ^JX'"}
                                                                                                                     1




                                          rnml                  IJV
                                                                '-^                      Vi'iihU-
                                                                                          V ri U ^
                                                                                           1   I    1                     NIR
                                       200                     3 8
                                       250                     1.5
                                       300                     0.80
                                       350                     0 86                       fl   77
                                       400                     0.74                       0 38
                                       450                     0.36                       0 24
                                       500                     0 96                       0 77
                                       550                                                0 20
                                       600                                                0 20
                                       650                                                0.20
                                       700                                               0 20                            U. JU
                                       750                                               0 20
                                       800                                               0 20                            U.Ho
                                       850                                               0 20                            U.JO
                                       900                                               0.20                            0 62
                                       950                                               0 20
                                      1000                                                1.2                            0 66
                                      1050                                               2.0
                                      1   100                                            3.0                             0 62
                                      1150
                                      1200                                                                               0 69
                                      1250                                                                               \J   .Jo
                                      1300                                                                               ft   ^9
                                      1350                                                                               0 48
                                      1400                                                                               0.48
                                      1450                                                                               0.44
                                      1500                                                                               0.42
                                      1550                                                                               0.42
                                      1600                                                                               0.5
                                      1650                                                                               0.8
                                      1700                                                                               1.9
                                      1750                                                                               3.2
                                      1800                                                                               4.6




                                 UV SCF and Vis/NIR SCF Relative Expanded Uncertainties (k = 2)
  5



                                                                                                                                           •   UV                                    n
                                                                                                                                                                                    i.

                                                                                                                                           = Visible                                &

                                                                                                                                           A NIR                               ii




                                                                                                                                                                           &
                                                                                                                                                                                "
                                                                                                                                                                      &
                                                                                                                                                                      it
                                                                                                                                                                      A
                                                                                               /
            (a)   UV Relative Expanded Uncertainty (A = 2)
                                                                                                                                                                  /
                                                                           - 2)      ^                  Relative Expanded Un certaint> (A = 2)
                                                                                                                                                              ^
                    J            (b) Vis Relative Expanded Unce rtainty (A




  0
                  """^^ /                              -_ J:
      200                  400                  600           800                 1000                    1200                      1400               1600                         1800

                                                                         Wavelength |nm|


Figure 2.1. The relative expanded uncertainties (k = 2) for NIST spectral power
responsivity measurements in the (a) UV, (b) visible, and (c) NIR.        Three
different detector types are used as working standards for the UV, visible, and
NIR regions.




                                                                            5


Descriptions of each Service ID number are provided below.


3907 IC - UV Silicon Photodiodes
NIST will supply customers with an OSI Optoelectronics'* model UV-100 windowed silicon
photodiode characterized in the ultraviolet (UV) spectral region. The UV silicon photodiode
includes the measured spectral power responsivity [A/W]^ from 200 nm to 500 nm in 5 nm steps.
The 1 cm^ photosensitive area of the photodiodes is underfilled for the measurements with a
beam of diameter -1.5 mm. The spectral power responsivity is measured at radiant power levels
of less than 20 |liW. The relative expanded uncertainty ranges from 0.3 % to 4 %, depending on
the wavelength.     The spatial uniformity of responsivity over the photosensitive area is also
measured at 350 nm.

39072C - Recalibration of UV Silicon Photodiodes
Recalibration of UV silicon photodiodes previously supplied by NIST (under 3907 IC)                                   is

performed by measuring spectral responsivity from 200 nm to 500 nm.

39073C - Visible to Near-Infrared Silicon Photodiodes
NIST will supply customers with a Hamamatsu model S2281 windowed sihcon photodiode
characterized in the visible to near-IR spectral region. The spectral power responsivity of the
photodiode is measured from 350 nm to 1 100 nm in 5 nm steps. The 1 cm"" photosensitive area
of the photodiodes is underfilled for the measurements with a beam of diameter ~1 mm. The
spectral responsivity is measured at radiant power levels of less than 1 |liW.    The relative
expanded uncertainty ranges from 0.2 % to 3 %, depending on the wavelength. The spatial
uniformity of responsivity over the photosensitive area is also measured at 500 nm.

39074C - Recalibrafion of Visible to Near- Infrared Silicon Photodiodes
Recalibration of visible to near-infrared silicon photodiodes previously supplied by NIST (under
39073C) is performed by measuring spectral power responsivity from 350 nm to 1 100 nm.

39075S - Special Tests of Near-Infrared Photodiodes
Special        of customer-supplied near-infrared photodiodes are performed by measuring
            tests
spectral power responsivity from 700 nm to 1800 nm. A beam of diameter ~1       is centered on     mm
and underfills the photosensitive area. The spectral power responsivity is measured at radiant
power levels of less than 1 |iW. The relative expanded uncertainty ranges from 0.5    to 4.5               %         %
or greater, depending on the wavelength and the individual item measured. Customers should
communicate with one of the technical contacts listed in Sec. 2.4 to discuss details before
submitting a formal request.


39077C - UV to Near-Infrared Silicon Photodiodes
NIST will supply customers with a Hamamatsu model S2281 windowed silicon photodiode
characterized in the visible to near-IR spectral region.               The spectral power responsivity of the
photodiode is measured from 200 nm to 1 100 nm in 5 nm steps. The 1 cm' photosensitive area




    OSI Optoelectronics in Hawthorne, CA. acquired UDT Sensors, Inc. ( http://w'W"W'.udt.coni/).
^   For clarity, the coherent SI unit is given in brackets for many quantities used in this publication.   Of course, SI
multiples and submultiples of these units may also be used.




                                                            6


of the photodiodes is underfilled for the measurements with a beam of diameter ~1 mm.              The
spectral power responsivity is measured at radiant power levels of less than    1   |iW.   The relative
expanded uncertainty ranges from 0.2     % to 4 %, depending on the wavelength.            The spatial
uniformity of responsivity over the photosensitive area is also measured at 500 nm.


39078C - Recalibration of UV to Near-Infrared Silicon Photodiodes
Recalibration ofUV to near-infrared silicon photodiodes previously supplied by NIST (under
39077C) are performed by measuring spectral power responsivity from 200 nm to 100 nm   1




39080S - Special Tests of Radiometric Detectors
Special tests of radiometric detectors in the ultraviolet, visible, and near-infrared regions of the
spectrum can be performed.     Detector characteristics that can be determined in this special test
include spectral responsivity and    quantum efficiency    (electrons per photon).         For example
detector responsivity can be measured between 200 nm and 1800 nm at power levels less than
4 jiW. The relative expanded uncertainty ranges from 0.2       %
                                                           to 13        %
                                                                    or greater, depending on
the wavelength and the individual item measured. Since special tests of this type are unique,
details of the tests should be discussed with one of the technical contacts listed in Sec. 2.4 before
submitting a formal request.


3908 IS - Special Tests of Photodetector Responsivity Spatial Uniformity
Special tests consisting of measuring the relative changes in responsivity across the
photosensitive area (spatial uniformity) can be performed for customer-supplied photodetectors.
The uniformity is typically measured at a single wavelength in 0.5 mm spatial increments with a
beam diameter of ==1.5 mm in the 200 nm to 400 nm spectral region at power levels less than
20 \iW, and a beam of diameter      mm   in the 400 nm to 1800 nm spectral region at power levels
less than 1 luW. The relative expanded uncertainty ranges from 0.0024 % to 0.05 % or greater,
depending on the wavelength and the individual item measured. Customers should communicate
with one of the technical contacts listed in Sec. 2.4 to discuss details before submitting a formal
request.


2.2    Measurement Limitations

There are a few limitations on the types of photodetectors that can be measured in the NIST
calibration services. Because of the beam size of the comparators, the detector's active area
must be greater than 3  mm in diameter. Due to the monochromator flux level, an amplifier gain
of lO^V/A to lO^V/A is typically required; thus the photodiode dynamic impedance (shunt
resistance) must be greater than 10 kQ. (See Sec. 6.1.1 for more detail.)


                                                                      UV SCF and Vis/NIR
Physical size and weight are limited by the translation stages used in the
SCF. Detector packages submitted for testing are limited in size to approximately 20 cm by
20 cm by 20 cm and 2 kg.

The photodetector signal (output current) connection must be clearly identified and preferably
provided by a 50 ohm coaxial Bayonet Neill Concelman cormector (BNC) connector. The
radiometer or photometer must have an analog output voltage. Instruments without an analog
output, having only digital display (or analog meter) and/or only digital interface, will not be
accepted.




                                                 7


      How to Order Calibrations
1 )   Reference the Service ID number(s) on the purchase order.

Details of Service ID numbers 39075S, 39080S, and 3908 IS should be discussed with one of
the technical contacts hsted in Sec. 2.4 prior to submitting a formal request.


2)    Purchase orders should be sent to:

             Calibration Services
             National Institute of Standards and Technology
             100 Bureau Drive, Stop 2300
             Gaithersburg,      MD
                                 USA 20899-2300

             Phone number:           (301)975-2092
             FAX number:             (301) 869-3548
             E-mail:                 calibrations@nist.gov
                            ^



             Web page:               htt p://ts.nist.gov/'calibrations


3)    Include the following information on your purchase order:


      A)     Service ID number(s)
      B)     Manufacturer, model, and serial number of the test item(s)
      C)     User's name (technical contact), phone number, and email address
      D)     Name and mailing address of the person to receive the calibration report(s)
      E)     Billing address
      F)     Shipping address
      G)     Instructions for return shipment (the fee quoted does not include shipping costs)
      [Note: If nothing is stated, NIST will return by common carrier, collect, and uninsured.]


4)    The cost for special tests is based on the actual labor and material costs involved and
      customers are responsible for all shipping costs.

5)    NIST policy requires that non-US customers prepay for calibration services.             Please
      contact Calibration Services to arrange for prepayment.


6)    Please see the NIST Calibration Services web page (htt p ://ts. n ist. gov/calibrations ) for a
      complete list of NIST calibration policies.

7)    All test items should be shipped to the following address:


Jeanne Houston or Thomas Larason
NIST
Building 221 / Room B208
100 Bureau Drive, Stop 8441
Gaithersburg,     MD
                  USA 20899-8441




                                                 8


2.4    Technical Contacts

For technical information or questions contact:

               Jeanne Houston         (301) 975-2327      email: ieanne.houston(a-;nist.^ov
               Thomas Larason         (301) 975-2334      email: thomas.lara$on((6:nist.gov
               or fax                 (301) 869-5700




Technical information can also be found on the following web page:

       http ://phvsics.nist.gov/photodiode




                                                  9


3.      Measurement Theory

This section describes the theory and the mathematical basis for the measurement methods used
for the services outlined in this pubhcation.    The measurement equation is presented and the
generalizing assumptions are discussed.      The measurement equation is then used in estimating
the uncertainties in Sec. 7.    The calibration method, detector substitution, is described first in
general and then in detail.


3.1     Measurement Equation

Developing the measurement equation is fundamental to understanding the physics and optics
involved with the measurement.        This derivation provides an analytical foundation for the
measurement process and the associated assumptions and approximations. The measurement
equation is also fundamental to the analysis of the uncertainty of the measurement. In essence,
the detector comparator instrument is similar to a spectroradiometer but compares the response
of detectors rather than the irradiance of sources. Thus, the measurement equation developed for
a general spectroradiometer can be adapted to detector spectral responsivity measurements.


The measurement equation presented here for spectral responsivity is developed following the
general procedure described in chapter 5 of the Self- Study Manual on Optical Radiation
Measurements [28] and is similar to the development of Eq. (7.18) in Ref [29] for spectral
irradiance when using a monochromator-based spectroradiometer. The measurement equation
for spectral responsivity is:


                     V(A,AX,A,)= llE,(x,y,A„A)-s{x,y,A)-6A-dA,                                       (3.1)
                                     AAA


where V{A,AA,Af^)     is   the output signal (typically in volts or amperes);   E^{x,y,AQ,A)        is   the

spectral   irradiance function in X of the comparator system at detector position x,y for a
wavelength setting of Ao; s{x,y,A) is the spectral radiant power responsivity of the detector; A is
the area of the radiant power beam at the detector (See Fig. 3.1.); and              is   the wavelength
interval for which the value    of Ex is not zero (i.e., the full-width bandpass).        This equation is
equivalent to Eq. (7.1) [29], with some minor changes in the notation, where A and AA are left
symbolically in V to indicate that V depends on how these elements are chosen.

To simplify the analysis, the responsivity ^ is assumed uniform throughout A, so,

                                       s{x,y,A) = s{A)   .                                           (3.2)


Thus, the responsivity s is no longer dependent on position (x,y) and can be removed from the
area integral:


                        V(A,AA,A,)= js{A)- jE,{x,y,A„A)-dA-dA.                                       (3.3)
                                       AA     A




                                                  10


The area integral of irradiance gives the spectral radiant power function of the comparator
system at the detector:


                     ^D,x(^'^)= lE,{x,y,AoaydA = T(Ay0,(A„A),                                    (3.4)
                                     A



where 0^(1^, A) is the output power from the monochromator and t{A) is the transmittance of
the optics (and atmosphere) between the monochromator and the detector (See Fig. 3.2.).


Considering only the spectral dependence of the signal for any given A, the measurement
equation can be written:


                           V{AA,A^)= ^s{A)-T(A)-0^(A,,A)-dA.                                     (3.5)




Equation (3.5) is the power (or flux) equivalent to Eq. (7.1b) [29]. Introducing the slit-scattering
function z(Aq -A) to the measurement equation allows the spectral radiant power function of the

monochromator 0^(Aq,A)        to   be written as the product of two functions (with appropriate
normalization):


                                   0,(A„A)^z(\-Ay0,,(A),                                         (3.6)



where the slit-scattering function z{A(^-A)      is   dependent only on the difference between the
wavelength setting of the monochromator and the wavelength of the flux (power) and the
"spectral flux" factor 0^^   is   dependent only on the wavelength of the flux.   The factor <Z>,-,   is


the spectral radiant flux at Xq, 0^{Aq), and is equivalent to the responsivity factor / introduced in




                                                  11


                                                                                          :




Eq. (7.12) [29]. Both the sHt-scattering function z{Aq-A) and the factor                  can be determined

experimentally, although the latter requires deconvolution from the measured output flux
(power) of the monochromator. The output signal Vcan now be expressed as:


                              F(AA,AJ= j^(A)T(/L)-z(^-/l)-0f,(/L)-dA.                                 (3.7)




Equation (3.7) is the power equivalent to Eq. (7.13) [29] and is in a form that can be used for
finding the spectral power responsivity of a detector.    It is a measurement equation for a

spectrally selective source instead of a spectrally selective detector (spectroradiometer).          If the
product     s   T-0^y^   is    approximately constant (or linear) over the spectral range for which

z(/iQ   -X) is significant (i.e., within AA) and z is approximately symmetrical with respect to Xq,
Eq. (3.7) can be written:


                          v{^x,x,)^s{x,)T[x,)0,^M                                                     (3.8)
                                                             A/i




Equation (3.8) is the equivalent flux version of Eq. (7.18) [29]. Implicit in this derivation is the
assumption that the slit-scattering function z(Aq-A)               does not change with the wavelength
setting Iq of the monochromator (that is, the dispersion is the same for all wavelengths) and thus
z{A,q   -X) need only be measured once.          Optical aberrations, scattering, and diffraction are also

assumed to be the same whether a monochromatic beam is varied in X over the monochromator
bandpass, AA, or Xq of the monochromator is varied over a beam of fixed wavelength X.

Equation (3.7) is the measurement equation for an ideal monochromator.               A real monochromator
system has spectrally scattered light (also known as stray-light or out-of-band radiation and
hereafter will be referred to as simply stray-light) due to imperfections in the monochromator
(and other optics).       This is light from outside the spectral region Ai which is scattered into the
exit    beam path and which contributes to the measured signal.                  Adding a stray-light term,
F,,(Ai,/Lo),to Eq. (3.8) gives:


                  v{^x,x,)=s(x,)T{x,)0,^M \z{x,-X)dx + vS^x,x,),                                      (3.9)


where                         V^,(^X,X^)=   ^s{X)-z{X^- X)-T(X)-0,y^(X)-dX   .                       (3.10)



Equation (3.9) separates the measurement equation into two parts, the first term represents the
in-band signal and the second term represents the out-of-band signal as indicated by the limits on
each integral. The Vs\ term in Eq. (3.9) is typically small for radiometric measurement systems
(especially m a system using a double monochromator) and is normally ignored in the "routine"
measurement equation but is included in the uncertainty estimate calculations in Sec. 7.1.2.

The integral remaining in the first term can be evaluated and combined with the "spectral flux"
factor 0^^ to give an expression for the power leaving the monochromator 0[




                                                       12


                                                                                               (3.11)
                                           A/i




Using Eq. (3.11), the measurement equation (Eq. (3.9)) can now be written in a form that is
easily applied to the situation of measuring detector spectral responsivity:


                              V(AA,A,) =   sM-tM-0'M.                                          (3.12)


Before extending the generalized measurement equation, Eq. (3.12), to the experimental
protocols used in the comparator facilities, it is important to reiterate the simplifying
assumptions that were made in its development.

3.1.1   Approximations

The assumptions made in the development of the measurement equation, Eq. (3.12), are
summarized and discussed below. The development of the measurement equation followed the
procedure described in chapter 5 of the Self-Study Manual on Optical Radiation Measurements
[28] and does not include parameters for time, polarization, or incident angle; nor does it include
environmental parameters such as ambient temperature or humidity, corrections for diffraction
effects (departure from geometrical (ray) optics), and nonlinear responsivity.


A key requirement to detector-based radiometry is that detector responsivities are stable over
time.   In general, the light from any monochromator system will be polarized and the effect of
polarization on the responsivity of the detectors needs to be evaluated.    However, polarization is
not a problem when the detectors are measured at normal incidence to the optical axis (and the
detector surfaces are isotropic). The effect of the converging beam angle on the reflectance (and
transmittance) from the detector surface (and window) is small compared to the variance of
repeated measurements and is typically neglected. However this is not the case when filters are
used with the detectors (e.g., photometers), especially interference filters, where the transmission
is a strong function of the angle of incidence.    Also, the detector area must be larger than the
optical beam so that all of the optical radiadon is collected by the detector (i.e., the detectors are
underfilled). This also requires that the detector field-of-view (FOV) be larger than the optical
beam from the comparator system. The detector size and FOV of the typical 1 cm^ photodiodes
NIST provides meet these requirements.

Humidity can affect the power reaching the detectors by changing the transmittance of the
system, but this does not affect the measurements since the optical path length is constant during
the measurement. Thus, if the humidity change is small over the time of the measurement, any
change in the power reaching the detectors is canceled out of the measurement. Humidity can
also affect the detector itself (or its window). For example, with windowless silicon photodiodes
the absorption of water by the SiOi surface passivation layer changes the photodiode reflectivity,
which changes the detector responsivity [30]. Typically, for a windowed detector in the
laboratory, an effect due to water absorption (onto the detector or window) is not obser\'ed.


The temperature variation of the laboratory is small (typically < 0.5 °C) over the measurement
time; therefore, the responsivity temperature dependence is neglected over most of the spectral
region. The temperature dependence can be applied as an additional uncertainty term when it is
of concern, as near the band-edge of a semiconductor.




                                                 13


Diffraction effects can be estimated from the relationship [31, 32]:



                                            d'=2A4--,                                             (3.13)
                                                      d

where 6^ (in radian) is the diffraction angle (for the first Airy disk), X is the longest wavelength
of the system, and d is the diameter of the aperture at the monochromator exit slit (the smallest
aperture in the system). For the Vis/NIR SCF /I ~ 2 |Lim andd- 1 mm which gives:



                                    =2.44 x-i^ = 4.88x10 ' «5mrad.                                (3.14)
                                            1   mm
The Vis/NIR SCF has a focal ratio (/^number or //#) of ~ 9 giving a beam angle of =^ 110 mrad
which is over 20 times greater than the diffraction limit. For the UV SCF (A = 0.5 jim,
J~ 1.5 mm, and //#= 5) the diffraction effects are even smaller due to the shorter wavelengths
of the Hght. In this case, the beam angle is ~ 200 times greater than the diffraction limit. Thus
diffraction effects can be ignored for most UV, visible, and near-IR systems of the type
described in this publication. Likewise, coherence effects are negligible [33] and are ignored in
the analysis of these comparator systems.


The responsivity, s, is assumed uniform throughout the area A of the incident beam on the
detector.      In practice, this is accomplished by reducing A (both mechanically with apertures and
optically via imaging optics) so that s is uniform over A.     This limits the amount of flux (power)
that can be delivered to the detector but this does not hinder the responsivity measurements for
typical photodiodes. Deviations from this approximation are treated as uncertainty terms.


Certain       assumptions were made about the
                                            comparator system itself, [29] primarily the
monochromator. Two assumptions are that the dispersion remains the same for all wavelengths
and that the slit-scattering function z{\ - A) does not change with the wavelength setting, Xq, of
the monochromator.          These approximations are not included in the uncertainty analysis because
their combined effect was determined to be negligible.         This allows   z(/Iq   -A) to be measured
only once for an instrument and used over the entire spectral range. Another assumption is that
optical aberrations, scattering, and diffraction are the same whether the wavelength /I of a
monochromatic source is varied over the monochromator bandpass AA or whether the
monochromator wavelength setting ao is varied over a monochromatic source of wavelength X.
Also z{Aq-A)         is   assumed approximately symmetrical with respect to Aq; this assumption has
been experimentally verified for the two monochromators described in the spectral comparator
facilities.



The product s-r- 0^^^ is assumed to be linear over the monochromator bandpass, Al.           In practice,

this is effected by reducing the slit widths until 5 -0^^^ is linear over AA.   Reducing the bandpass
also reduces the amount of optical power (flux) that can be delivered to the detector, but this is
not a limitation for typical measurements.          Most measurements are made using a broadband
source to provide a wide range of measurement wavelengths.             However, the assumption that
s            is linear over AA may not be valid with some arc and discharge sources (primarily used in
    0f   y




                                                     14


the UV) that can have strong spectral variations in output intensity. Typically, the variations are
small and are treated as uncertainty terms.


Stray-light is light from outside the monochromator bandpass Ai that is scattered into the beam.
The amount of stray-hght depends greatly on the design of the monochromator. The amount of
stray-light in the transmitted flux is typically negligible for double monochromator systems
(systems with two dispersing elements), but not for many single monochromator systems. The
two monochromators in the comparator facilities have double dispersion elements, prism-grating
or double-grating systems.      Because the   stray-light in the   comparator systems   is   small in
magnitude, it will not be included as a correction term in the measurement equation, but will be
evaluated and treated as a term in the uncertainty budget described in Sec. 7.


Spatially-scattered light is light thatis scattered outside of the beam area, A.     The amount of
spatially-scattered light depends  on the quality and condition of the optics in the beam path.
Errors caused by spatially-scattered light cancels if the test and standard detectors have the same
size or are much larger than the beam area, A. It can be significant when the test detector area is
small and approaches the diameter of the beam. For this reason, detectors with diameters of less
than 3  mm  are not accepted for calibration. This error is evaluated and corrected if the detector
diameter is less than 5 mm. The uncertainty of this correction is included in the uncertainty
budget in the UV and Vis/NIR SCF measurements.


3.2     Substitution Method

The substitution method transfers the responsivity (output divided by input) of a standard
detector to an unknown (test) detector. This method has a number of advantages that will be
discussed in general and applied specifically to photodetectors.     In this section, a measurement
equation will be developed for the substitution method. The general assumptions made in its
development and their consequences are then discussed. Finally, the measurement equation as
applied to the NIST Spectral Comparator Facilities is developed.


3.2.1   General Substitution Method

The output (signal) Y from a detector (or system) with a linear response can be written in
general:


                                                                                               (3.15)


where 7x is the signal (e.g., in ampere) from the detector, .^x is the responsivity of the detector
(e.g., in AAV), and Xy, is the input to the detector (e.g., in W).    Similarly, the signal from a
standard detector with a known responsivity 5s is given by:


                                                                                               (3.16)


Dividing Eq. (3.15) by Eq. (3.16) we have:


                                                                                               (3.17)




                                                 15


If the input   X to each system      is   assumed to be constant (this is the basis of the substitution
method), solving for the detector responsivities Sx gives:


                                                                                                 (3.18)



Thus, using the substitution method, the standard detector responsivity 5s is scaled by the ratio of
the outputs.    In essence, the standard detector quantifies the input       power X [W] to the test
detector.


3.2.2   Photodetector Substitution

Photodetector responsivity measurements by detector substitution can be made using Eq. (3.18)
and the following equipment: a broadband source, monochromator, focusing optics, and standard
detector.  A block diagram of the photodetector substitution method is shown in Figure 3.2. The
radiant power (flux) <t> is the output power from the source that enters the monochromator. The
spectral radiant power      is the output power from the monochromator and r is the transmittance

of any optics (and the atmosphere) between the monochromator and the detector. The spectral
radiant power received by the detectors is        (P^-^^   =t-0^.



                             Monochromator
            Source                                              Optics              Test
                               (?i   selection)




                                                                                  Standard


        Figure 3.2. Block diagram of photodetector substitution method.


Using Eq. (3.18) assumes that the source is stable over the comparison time, This is generally
true for incandescent sources (i.e., quartz-halogen (QTH) lamps), used in the VIS/NIR
comparator, but less true for arc sources, used in the UV comparator.

Substitution can be done in two ways.           One way is to substitute the test detector and standard
detector at each wavelength and another is to repeat the wavelength scan for each detector.        The
former method has an advantage that the results are not affected by the drift of the source
between wavelength scan, but the measurement is slower. The latter method is subject to
possible drift of the source during the wavelength scan, but the measurement is faster.  The latter
method is employed in the NIST SCF facilities, with the addition of a monitor detector as
described in the next section. The stability of the source can be the limiting factor in the signal
noise of the detectors.




                                                           16


3.2.3   Substitution Method with Monitor

Measurement          due to source power fluctuations are minimized by introducing a
                 errors
beamsplitter and monitor detector into the measurement setup. Figure 3.3 illustrates the
photodetector substitution method with monitor. Here 0^ x - ^bs ^ ^)                         '   '     is the   power received by
the detectors and 0^^     ^^
                               = Pbs   "
                                           ^   "
                                                   ^x     the power received by the monitor.             The transmittance and
reflectance of the     beam        splitter             are   ibs   and   pbs,   respectively.       The monitor detector and
beamsplitter are assumed to be stable (constant) over the time of the measurement.                                   Thus the
monitor signal can be used to normalize the signals from the test and standard detectors. That is,
the signal ratio of the test detector to monitor or standard detector to monitor will be constant
regardless of the source fluctuations and the signal levels. By simultaneously measuring both
the monitor detector signal and test detector or standard detector signal, source fluctuations on a
time scale greater than the signal sampling rate are effectively eliminated.




                               Monochromator                                                 Beam
        Source                                                        Optics                                         Test
                                (k selection)                                               Splitter
                   0                                          01                   r0K

                                                                                 0u).=phs-r0\


                                                                                           Monitor                 Standard


        Figure 3.3. Block diagram of photodetector substitution method with monitor.


3.2.4   Measurement Equation Applied to the SCFs

The actual measurement equation for the SCFs is now developed. Dropping the X notation and
changing the sub- and superscripts for clarity from Eq. (3.12), it can easily be shown that the
total signal, Ft,x, from a detector x and an amplifier is:


                                                   V,.-s^-G^-T^-0^+V^^,                                                       (3.19)


where 5x is the detector spectral power responsivity in A/W, Gx is an explicit gain term for a
transimpedance amplifier in V/A, Tx is the transmittance of any optics (and the atmosphere)
between the monochromator and the detector, 0^ is the output power from the monochromator in
W, and Fd,x is the dark signal (sometimes called the "output offset voltage") in V, i.e., the signal
measured when no flux is incident on the detector. In practice Fd,x is found by measuring the
signal from the detector with the shutter closed at the exit slit of the monochromator. For the
UV and Vis/NIR SCFs there is negligible difference between the background signal (with the
source blocked before the monochromator and shutter open) and the dark/offset signal (with the
shutter closed). The net signal (or just signal)  is the signal due to the radiant power recei\ ed

by the detector:

                                           V.-V^.-V,,=s^-G^-T^-0^.                                                            (3.20)




                                                                      17


                                                                                                                                     "




This is the "routine" measurement equation for the substitution method depicted in Fig. 3.2. The
measurement equation        for the "substitution                             method with monitor"                                                   (Fig. 3.3)   is   written            by
expHcitly including the transmittance ibs and reflectance /?bs of the beam splitter assembly (which
also contains the reflectance of the monitor turning mirror).                                                                            Implicit in this equation                   is   the
assumption that the path length from the beam splitter to the monitor is the same as the beam
splitter to the working standard or test detector. Both comparator systems record simultaneous
measurements taken with both the detector and monitor. The signals from the test detector x and
monitor detector mx are:


                                  ^=^.x-^x=^x-Gx-^bsx-^x-^x,                                                                                                                     (3.21)


and                                = K,^^ -                 „^ = s^^                          •
                                                                                                  p^sx         '
                                                                                                                   ^x       "
                                                                                                                                    ^x   •                                       (3-22)


The ratio of these two signals is:


                                   R^=^= ^x-^x-^^x-r.-^.                                                                        ^
                                                                                                                                                                                 (3.23)
                                                  ^mx       "^mx     -^^mx        "
                                                                                          Asx     *
                                                                                                      ^x   '
                                                                                                               ^x

where t^^^^   •

                ^x'   the fraction of power (flux) received by the test detector, and yc^sx                                                                             "
                                                                                                                                                                            ^x   '
                                                                                                                                                                                     ^x
the fraction of power (flux) received by the monitor.


There is a similar ratio for the two signals from the working standard detector and monitor:

                                                                                    T -0
                        r
                                       Jl
                                                _ V _          <i
                                                               "^s
                                                                         -G
                                                                          '^s
                                                                              -T
                                                                               ^bss
                                                                                                                                                                                 (3 24")
                                            X      rr                    ^                                     JC^                                                               ^          '




                                                       ms    '^ms            ms           /^bss                    s




Dividing Eq. (3.23) by Eq. (3.24) (taking the ratio of the ratios) gives:


                      ^x _        '^x-<^x-^bsx-^x-^x                              -^ms-^^ms-Ass-^s-^s
                                                                                                                                                                                 (3.25)
                                 ^mx -^^mx         •
                                                       Asx -^x ^x    '
                                                                                           h ^, ^bss   '
                                                                                                                        '




Looking at Eq. (3.25),      it    is    now seen that variations or drifts in the source flux or system
transmittance during the time between the                                 measurement of the test detector and the working
standard detector are canceled by the monitor detector.                                                              If the beamsplitter transmittance                                    and
reflectance, monitor detector responsivity,                               and amplifier gain are                                                   stable (constant) over the
comparison time, that is,         r,,,          ^r,^^, Asx = Pbss                     ^
                                                                                                      = ^ms and G^, =G„^, these terms cancel,
leaving:


                                                            K^s_^:G^
                                                                                                                                                                                 (3.26)



Solving Eq. (3.26) for the test detector spectral responsivity                                                                               5x   and substituting the signal
measurements into the ratios we have:




                                                                              18


                                                Vmx   _
                                                          G   s
                                                                                           (3.27)




This is the working form of the measurement equation. Note that it still has the general form:


                                                                                           (3.18)



Depending on how the monochromator wavelength scale is calibrated, a correction term may be
needed when the responsivity curves of the test and working standard detectors have different
slopes.  If the centroid wavelength of the bandpass is used to calibrate the monochromator
wavelength scale, then there is no correction term. But if the peak wavelength of the bandpass is
used, then Eq. (3.27) requires a correction term. Thus the measurement equation for spectral
responsivity, 5x, (in AAV) becomes:



                                                          bw '                             (3.28)



where Cbw is a correction term due to the bandpass of the monochromator and is referred to as
the bandpass error. Like the stray-light term, the bandpass error is small and can be ignored in
the "routine" measurement equation.      The bandpass error is described in Sec. 7.2.2 as an
uncertainty term.




                                                19


4.     Equipment Description

In this section the components and associated electronics of the Visible to Near-Infrared Spectral
Comparator Facility (Vis/NIR SCF) and Ultraviolet Spectral Comparator Facility (UV SCF) are
described.


4.1    Visible to Near-Infrared Spectral Comparator Facility (Vis/NIR SCF)

The Vis/NIR SCF is a monochromator-based system that typically measures the spectral power
responsivity of photodiodes in the 350 nm to ISOOnm spectral region.   The Vis/NIR SCF
operates from 350 nm to        llOOnm using silicon photodiodes as working standards and from
700 nm to 1800 nm using indium gallium arsenide (InGaAs) photodiodes as working standards.
The spatial uniformity of a detector's power responsivity can also be measured.

The Vis/NIR SCF uses automated translation stages to position the photodetectors for
measurement. The test detectors as well as the working standards are fixed onto optical mounts
                                         A variety of sources can be selected. Typically a 00
that rotate and tilt for accurate alignment.                                                  1

W quartz-halogen lamp is used as the source in the Vis/NIR SCF. A shutter is located just after
the monochromator exit slit. A monitor detector located after the monochromator measures
source fluctuations.The detectors and the exit optics are enclosed in a light tight box. A
diagram of the Vis/NIR SCF is shown in Fig. 4. 1   Each of the primary components is now
                                                      .




described in greater detail.




                        Light Tight Enclosure                                           Sources



                               Beam                       013
                           Splitter                       C ^
                                   Monitor                ~ J?
                           jcSx.   Detector


                                                   Prism - Grating
                                                Monochromator


                                         Shutter




        Figure   4.1.   Visible to Near-Infrared Spectral Comparator Facility (Vis/NIR
        SCF).




                                                20


                                                                                                                                                          L




4.1.1        Vis/NIR Source and Input Optics

Typically the Vis/NIR SCF uses a 100                                   W
                                              (12 V) quartz-halogen lamp that is constant-current
controlled for stability. The lamp is used over the spectral range of 350 nm to 1800 nm. An
integrating sphere with a spectral-line discharge lamp input is used as a source for cahbrating the
wavelength scale of the monochromator. A third source position is available for investigational
use. A helium-neon (HeNe) alignment laser can be used as a source in the Vis/NIR comparator
as well. The spectral output power (at the detector) of the 100      quartz-halogen lamp with the                            W
Vis/NIR SCF monochromator is shown in Fig. 4.2.

A 46 mm x 61 mm flat mirror rotates on an automated stage for source selection. The source is
imaged by a stationary 15.24 cm diameter spherical mirror onto the entrance                                                                                     slit   of the
monochromator.

Safety considerations


Quartz-halogen lamps, lasers, and arc sources are potential eye hazards. The HeNe lasers used
for alignment are Laser Safety Class                                 II.    Care is taken to never look directly into any of the
sources or the laser beam. Shields mounted on the sides of the optical table inhibit direct visual
contact with the sources used with the comparator. Protective eyewear is worn when working in
proximity to these sources.


                 10




        5       0.1                                                                                                                                 1385 nm

        01                                                            (a) Vis/NIR SCF (100                   W Quartz-Halogen Lamp)
        o
        0.




               0.01    I    I   I'    I    I   I   I    I
                                                             I   I     I    I    I   I    I    1     - ---------
                                                                                                     I   I    I    I     I   I   I    I     I   I    I




                      200            400               600                 800                1000                1200               1400                1600     1800

                                                                                 Wavelength (nm)


             Figure 4.2. The spectral power typically incident on the detectors in the (a)
             Vis/NIR SCF using the 100                           W
                                          quartz-halogen lamp and (b) UV SCF using the
             argon mini-arc as a source.




                                                                                     21


4.1.2   Vis/NIR Monochromator

The visible comparator uses a modified Applied Physics Corporation Cary-14 prism-grating
monochromator. The Cary-14 employs a 30° fused silica prism in series with a 600 lines per
millimeter echelette grating. The monochromator' s spectral range is 186nm to 2.65 \im, the
spectral range used in the Vis/NIR SCF is 350 nm to 1800 nm. In the typical measurement
configuration, the monochromator slits are set to 1 1 mm, giving an instrument
                                                          .                                  FWHM
                                                                                       bandpass
of 4 nm. A circular 1 1  .    mmdiameter aperture located just after the monochromator exit slit
determines the beam size. The exit beam is / /9. The monochromator has a stray-light rejection
of 10"^. Greater than 99     %
                            of the beam power lies within an area of 1 .5              mm
                                                                             diameter around the
optical axis.


4.1.3   Vis/NIR Shutter and Output Optics

A shutter, with a 25 mm diameter aperture, is placed after the monochromator exit slit and
aperture.


Two 15.24 cm diameter spherical mirrors and two 7.62 cm diameter flat mirrors image the exit
aperture of the monochromator with      1 : 1   magnification onto the detector.          The two flat mirrors
are used to optically fold the system and are not             shown in Fig. 4. 1   .   Mirrors do not produce
chromatic aberrations, and the astigmatism of the spherical mirrors is corrected (to first order) by
tilting the second spherical mirror perpendicular to the plane of the first spherical mirror [34].


4.1.4   Vis/NIR Translation Stages - Detector Positioning

The Vis/NIR comparator uses two orthogonal linear positioning stages to translate the test
detectors and working standard detectors. The horizontal stage travel range is 400 mm with a
manufacturer specified resolution of 0.1 |im and an accuracy of 0.2 )nm per 100 mm. The
vertical stage travel range is 50 mm with a manufacturer specified resolution of 0. 1 jim and an
accuracy of 0.25 |Lim per 25 mm.

Each detector can be manually translated along the Vis/NIR SCF optical axis for focusing. A
gimbal mount allows the rotation and tilt of each detector to be adjusted perpendicular to the
optical axis for alignment.


4.1.5   Vis/NIR Working Standards

The visible working standards (Vis WS) are four Hamamatsu model SI 337-101 OBQ sihcon
photodiodes with ftised quartz windows. This is a p-n photodiode with a 1 cm" active area. The
Hamamatsu SI 337 diode is a popular diode for radiometric standards, and the linearity,
uniformity, and stability of the Hamamatsu SI 337 diode has been well documented [35, 36].
The Vis WS are used for measurements over the spectral range from 350 nm to 1 100 nm.

For near-infrared measurements (700 nm to 1 800 nm), four GPD Optoelectronics Corporation
(formerly Germanium Power Devices) model GAP5000 InGaAs photodiodes mounted in
temperature-controlled housings are used as working standards (IGA WS). These photodiodes
have a 5    mm
             diameter active area.




                                                     22


Typically, two working standards are used for each spectral comparison measurement.                The
second working standard can be used as a "check" standard to verify that the measurement
process is operating normally, or is "in control."


4.1.6    Beam Splitter and Monitor Detector

Variations in the source intensity are corrected by using a beam splitter and monitor detector, as
discussed in Sec. 3.2.3.   The beam splitter is a 50.8 mm x 50.8 mm flat fused quartz plate.         A
35   mm x 46 mm flat oval mirror   is   used to optically fold the beam reflected off the beam splitter
to a convenient physical location for the     monitor detector.   Hamamatsu S1337-1010BQ silicon
and     EG&G Judson J16TE2-8A6-R05M-SC germanium photodiodes are used as monitor
detectors in the visible and NIR spectral regions, respectively.     Ideally, the monitor detector has
the same spectral responsivity as the working standard used for the measurement.           But for the
NIR region a small stray-light uncertainty component is included because of the IGA WS and Ge
monitor.


4.1.7    Alignment Lasers

Two HeNe lasers are aligned to the optical axis of the Vis/NIR comparator (defined by the
positions of the monochromator entrance and exit slits).      One laser is located in one of the source
                                                   The other is located inside the enclosure
positions and is typically used to align the detectors.
and is pointed "backwards" through the comparator to align the sources. It is not shown in
Fig. 4.1.


4.1.8    Enclosure

Each comparator has a light tight enclosure to eliminate the background light from the room.
This is essential because the routine measurements are all dc (optically unmodulated). The
enclosure is essentially a box that sits on the optical table and covers the exit portion of the
monochromator, shutter and output optics, and translation stages. The test detectors, working
standards, monitor detector, amplifiers, and other associated electronics are also housed inside
the enclosure.   Doors allow easy access to the equipment and detectors.

The enclosure also reduces the amount of dust settling on the detectors and exit optics.           An
exhaust fan is used to keep the temperature and humidity inside of the enclosure as close to that
in the laboratory as possible.   The temperature and humidity are monitored inside the enclosure
and in the laboratory.

4.2      Ultraviolet Spectral Comparator (UV SCF)

The UV SCF is a monochromator-based system that measures the uniformity and spectral power
responsivity of photodetectors in the 200 nm to 500 nm spectral region. The UV SCF is very
similar in configuration and operation to the Vis/NIR SCF. Only the differences between the
two will be described. A diagram of the UV SCF is shown in Fig. 4.3.




                                                   23


Light Tight Enclosure
                               Detector
  UV WS                        Carousel

                                                                                        Sources




                                                       QJU
                                                       > Q
                                Order
   Beam Splitter               Sorting
                                Fnterji
                                             Double Grating
                                             Monochromator
                                        tJ
        Monitor
                                Shutter
        Detector

          Figure 4.3. Ultraviolet Spectral Comparator Facility (UV SCF).


UV enhanced silicon photodiodes serve as the working standards for the UV SCF. A rotary
stage is used in the   UV SCF; currently only one test detector at a time can be measured. The test
and working standard detectors are fixed onto optical mounts that rotate and tilt. Motorized
translation stages position the test detector in the horizontal and vertical planes while the
working standards are positioned manually.

4.2.1     UV Source and Input Optics
The UV SCF uses a NIST-designed argon mini-arc as its source over the 200 nm to 500 nm
spectral range. The argon mini-arc was developed at NIST as a secondary spectral radiance
standard and has been well characterized [37]. The argon mini-arc is an intense, uniform UV
source, with argon gas flowing through the arc structure at ~ 35 kPa. The arc can be operated
from 30 A to 100 A, but is typically operated at ~ 40 A (and 60 V). The arc is cooled using the
normal facility 5.6 °C chilled water. The water runs through plastic, non-conducting tubing. An
integrating sphere with a spectral-line discharge lamp input is used as a source for calibrating the
wavelength scale of the monochromator. A third source position is available for investigational
use.  A helium-neon (HeNe) alignment laser can be used as a source in the UV comparator as
well. The spectral radiant power at the detector on the UV SCF with the argon mini-arc source
is also   shown in Fig. 4.2.

A 10.16 cm diameter flat mirror on a rotary stage is used for source selection.      The source is
imaged by a stationary 15.24 cm diameter spherical mirror onto the entrance             slit   of the
monochromator.




                                                 24


Safety considerations


UV filtering safety glasses are worn whenever the argon mini-arc source is      lit. Even with safety
glasses on, the argon mini-arc is never viewed directly.          The HeNe alignment lasers are Laser
Safety Class II.     Shields mounted on the sides of the optical table inhibit direct visual contact
with the sources.     Since very high currents are used, extra precautions are taken when using the
arc.    Care is taken to avoid accidental contact with the arc electrodes and to insulate the arc from
the optical table (and surroundings).        Also, to avoid overheating the arc and electrical shorts,
attention is paid that the cooling water is flowing before the arc is turned on and that no water
leaks exist. Non-conducting plumbing is always used.


4.2.2     UV Monochromator
The UV comparator uses a Spex 1680, 1/4 m double grating monochromator with 2840 lines per
millimeter gratings. The monochromator' s spectral range is 180 nm to 1000 nm. The spectral
range used in the detector comparator facility is 200 nm to 500 nm. In the typical measurement
configuration, the entrance and exit slits are circular 1 .5   mm diameter apertures with a bandpass
of 4 nm. The exit beam is / 15. Greater than 99        % of the beam power lies within an oval area of
diameters 2.0    mm and 2.5 mm around the optical axis.
4.2.3     UV Shutter and Output Optics
A shutter, with a 25 mm diameter aperture, is placed after the monochromator exit           slit.



One 15.24 cm diameter spherical mirror and one 7.62 cm diameter flat mirror images the exit slit
of the monochromator with            1:1   magnification.    Mirrors   are   used to prevent chromatic
aberrations.


4.2.4     UV Translation Stages - Detector Positioning
The UV comparator has optical mounts for one test detector and two working standard detectors
on a rotary positioning stage.    The maximum travel of the rotary stage is 360° with a
manufacturer specified resolution of 0.001° and an accuracy of 0.0014°. The test detector is
mounted on two automated orthogonal linear translation stages. The stages have a travel range
of 50 mm with a manufacturer specified resolution of 0.1 ^m and an accuracy of 0.25 \im per
25 mm. The test detector can be manually translated along the optical axis for focusing.

The working standard detectors are mounted on two manual orthogonal linear translation stages.
Each detector can be manually translated along the optical axis for focusing. A gimbal mount
allows the rotation and tilt of each detector to be adjusted perpendicular to the optical axis.


4.2.5     UV Working Standards
The ultraviolet working standards (UV WS) are two UDT Sensors, Inc.*^ model UVlOO silicon
                                                               The UVlOO is an inversion
photodiodes with quartz windows and 1 cm/ circular active areas.




6   UDT Sensors is now OSI Optoelectronics, 12525 Chadron Ave., Hawthorne, CA 90250, USA.



                                                     25


layer diode with enhanced resistance to   UV radiation damage. Typically two working standards
are used for each spectral comparison measurement.       The second working standard can be used
as a "check" standard to verify that the measurement process       is   operating normally, or is "in
control."


4.2.6     Beam Splitter and Monitor Detector

The beam splitter is a 50.8 mm diameter flat quartz plate.   A UDT Sensors UVlOO photodiode is
the monitor detector.


4.2.7     Alignment Lasers

Similar to the Vis/NIR SCF, two       HeNe lasers are used to align the optical path of the UV
comparator. The second laser is not shown in Fig. 4.3.

4.2.8     Enclosure

The UV SCF enclosure is similar in design and construction to that of the Vis/NIR SCF.

4.3       Electronics

4.3.1     Electronics - Signal Measurement

This section describes the electronics used with the   UV SCF and Vis/NIR SCF for detecting and
amplifying the signals from the photodetectors.        The   electronics for both comparators are
identical with some equipment shared between the two facilities.        Only the Vis/NIR SCF will be
described and the differences between the comparators will be noted.


Figure 4.4 shows a block diagram of the typical setup for measurements in the Vis/NIR SCF.
The design of the electronics and control of the UV SCF is very similar to the Vis/NIR SCF.
Four NIST built and characterized amplifiers are housed in one module for convenience and a
separate single amplifier is used with the monitor detector. The digital voltmeters (DVMs) are
computer controlled via an IEEE-488 bus. The two DVMs simultaneously measure the signals
from the monitor and one of the four detectors that can be moved into the SCF beam. One        DVM
has a multiplexed input for selecting any of four amplifier channels or temperature monitoring
inputs.     (Some detectors have temperature monitoring circuitry that produces a voltage signal
proportional to their temperature.)




                                                26


                                                                                                                 -

                                                    TE                                                                                        InGaAs
                                                    Temperature                                                                     Wurkintf Standard
                                                    Controller
                                                                                                                                              InC/aAs
                                                                                                                                    Working Standard
                                                                                                   Amplifiers



            Test Reports
                                                    DVM with                                          -•^ii
                                                                                                                                              Silicon

                                                    Multiplexer                                                                     Working Standard
             Computer
                                                    Input                        I   t                                             "^^^       Silicon
                                                                                 i   .

                                                                                                      :><j-:-l
                                                                                 !   1
                                                                                                                                    Working Standard
                                                             DVM
                                                                                                                                   Test Detector



                                                                                                                                   Test Detector

                                                                                                                     Temperature
         Instrument Control                                                                                          Monitoring
         and Data Stroage                                                                                            Input
             Computer

                                                             DVM
                                                                                                    Monitor
                                                                                                                        Silicon Monitor
                                                                                      Monitor TE    Amplifier

                                                                                     Temperature
                                                                                     Controller

                                                                                                                     Germanium Monitor
           Data Analysis                                Other
             Computer                                   Instruments




       Figure 4.4. Electronic block diagram of the Vis/NIR SCF.


The amplifiers are identical in design and operate with variable gains ranging from 1 0"* V/A to
lO^V/A.      References [3, 38] and several titles in the bibliography describe similar
transimpedance amplifiers and their operation. The schematic for the precision transimpedance
(I/V) amplifiers used in both the UV and Vis/NIR SCFs is shown in Figure 4.5.


                                                        \k
                                                    100 pf




                                                        }tCIZMZI>1-|
                                        10 kQ   90 kQ    900 kn    9   MQ




                        Input High I                                                                                   Output



                        Input Low   <

                                                                                                                       Output
                                                                                                                       Common



       Figure 4.5. NIST SCF precision transimpedance (W) amplifier circuit.




                                                                            27


The SCFs are typically operated as described above (DC mode), but with the addition of a
chopper in the optical beam, AC measurements are possible for special tests. AC measurements
are not discussed in this publication; see Ref. [39] for a detailed discussion of   AC measurements.
4.3.2     Electronics - Auxiliary Equipment

Temperature-controlled photodiodes can be used which require thermoelectric (TE) temperature
controllers shown in Fig. 4.4.   The following electronics not previously mentioned are also used
routinely: a 4-channel   TE temperature controller for the InGaAs working standards; a stand-
alone TE temperature controller for the germanium monitor; a digital I/O control unit for the
optical         and a laboratory environmental monitoring system.
          shutter;                                                         The environmental
monitoring system measures the temperature and relative humidity in the laboratory and in each
comparator enclosure.




                                                 28


5.       Spectral Power Responsivity Scale Realization

This section describes the determination of the NIST spectral power responsivity scale and its
traceability to a primary standard. The propagation of the scale, the operation of a cryogenic
radiometer, and the calibration of the transfer standards are briefly reviewed.       Then the
propagation the scale from the transfer standards to the working standards is described. Scale
realizations are scheduled every 12 to 18 months.


5.1      The Spectral Power Responsivity Scale Measurement Chain

The spectral radiant power responsivity measurement chain is shown in Fig. 5.1. The top of the
chain   is   the NIST-designed reference cryogenic radiometer called the Primary Optical Watt
Radiometer (POWR), which serves as the base of optical power unit. The second cryogenic
radiometer, the L-1 Absolute Cryogenic Radiometer (ACR) from L-1 Standards and Technology,
Inc. was verified for its low uncertainty by comparison with POWR. The L-1 ACR serves as the
secondary standard to calibrate transfer standard detectors at the Spectral Irradiance and
Radiance Responsivity Calibrations using Uniform Sources (SIRCUS) facility [27] in the
200 nm to 1 800 nm region. The transfer detector is used to calibrate working standard detectors
at the Spectral Comparator Facilities (Vis/NIR SCF and UVSCF), and then customers' detectors

are routinely calibrated against the working standard detectors at the SCFs.



                                         Primary Standard
                                             (POWR)

                                                 1       SIRCUS
                                        Secondary1 Standard
                                            (L-1 .\CR)


                                                         SIRCUS
                                         Transfer Standard
                                             Detejctor

                                                 1       SCF

                                         Working Standard
                                             Detector

                                                         SCF
                                                I
                                          Customer (Test)
                                             Detector



         Figure 5.1. Calibration chain for the spectral power responsivity measurements.




                                                29


The POWR and L-1          ACR are described in Sec. 5.2.                Transfer standards (TS) are detectors
designed to transfer the spectral radiant power responsivity scale from the cryogenic radiometer
to working standard (WS) detectors at the SCF.            Transfer standards must measure the same laser
sources as the primary standard and also operate                  at   much lower power levels in the lamp-
monochromator-based SCF. Also, windowed photodiodes used as working standards at the SCF
tend to have interference problems with the coherent laser emission used with cryogenic
radiometers. Transfer standards are required to be stable only during the transfer measurements.
Working standards, on the other hand, must maintain their responsivity scale for an extended
period of time (between recalibrations) since they are used to calibrate customers' detectors
throughout the year. The uncertainties in the scale realization and dissemination from the
primary standard cryogenic radiometer to the working standards used in the SCF are described in
Sec. Error! Reference source not found..


5.2     Cryogenic Radiometry

Cryogenic radiometers provide an absolute basis for optical power (flux) measurements at the
lowest possible uncertainties. They are used as primary standards for optical power at many
other national laboratories as well [35, 40-45].       A cryogenic radiometer is an electrical
substitution radiometer (ESR) that operates by comparing the temperature rise induced by optical
power absorbed in a black receiving cavity to the electrical power needed to cause the same
temperature rise by resistive (ohmic) heating.      Thus the measurement of optical power is
determined in terms of electrical power, watt, via voltage and resistance standards maintained by
NIST^. There are several advantages to operating at cryogenic temperatures (~ 5 K) instead of
room temperature. The heat capacity of copper is reduced by a factor of 1000, thus allowing the
use of a relatively large cavity. Also the thermal radiation emitted by the cavity or absorbed
from the surroundings is reduced by a factor of ~ 10^, which eliminates radiative effects on the
equilibrium temperature of the cavity. Finally, the cryogenic temperature allows the use of
superconducting wires to the heater, thereby removing the nonequivalence of optical and
electrical heating resulting from heat dissipated in the wires.    Consequently, most electrical
substitution radiometers, including NIST-maintained ESRs, operate at cryogenic temperatures.


The Optical Technology Division within NIST presently has two cryogenic radiometers that
provide the basis for the spectral radiant power responsivity scale: the NIST-designed POWR
(Figure 5.2), and the L-1 ACR [23] (Figure 5.3). The POWR is the primary U.S. national
standard for the unit of optical power.          It   has the capability to optimize its configuration for
measurements      in different spectral regions        and   for different input laser   Forpower levels.
optimized noise performance, it can operate at temperatures as low as 1.7 K for extended
periods. The L-1 ACR is also an absolute radiometer, but one whose operation is optimized for
          mW power levels in the UV to NIR spectral region. In comparison with POWR, the
the |LiW to
L-1   ACR is compact and mobile, which makes a convenient instrument to use for scale
                                                             it

transfers.  The relative combined standard uncertainty of the NIST cryogenic radiometer
measurements range from 0.01 % to 0.02 % in the visible region of the spectrum [27]. The
largest components of the uncertainty are those due to the systematic correction for the Brewster
angle window transmittance and the nonequivalence between electrical and optical heating.                   An



 Electrical standards are maintained in the Electronics and Electrical Engineering Laboratory at NIST.




                                                        30


intercomparison between    POWR   and the L-1 ACR    showed that these two standards agreed to
within 0.02 %, which is within their combined uncertainties as shown in Figure 5.4 [23].




       Figure 5.2.     The construction of the NIST Primary Optical Watt Radiometer
      (POWR).




       Figure   5.3.   The NIST L-1   ACR used in Spectral Irradiance and Radiance
      Responsivity Calibrations using Uniform Sources (SIRCUS).




                                             31


                                 4




                            p                                      <>


                            c
                                            tr
                                            <>
                                -1
                                            o-
                                -2
                                                   O 488 nm
                                     h
                                                         514 nm
                                -3                 O     633 nm



                                            L-1                   POWR
           Figure 5.4. Comparison of POWR and the L-1 ACR measurements showing the
           agreement between the ACRs. The error bars are the measurement uncertainty.


5.3        Calibration of Transfer Standards with a Cryogenic Radiometer

The cryogenic radiometers described above use lasers as their source and a variety of transfer
detectors to disseminate the spectral power responsivity scale.     Historically, the scale was
realized using the High Accuracy Cryogenic Radiometer (HACR) [25] at nine discrete laser lines
in the visible wavelength range. A physical model was developed to interpolate the responsivity
of silicon trap detectors over the spectral range from 405 nm to 920 nm [24]. Outside of this
spectral range, the detector responsivity scale was based on pyroelectric detector with a
spectrally flat responsivity [21].      While the pyroelectric detector had a spectrally flat
responsivity, its absolute responsivity value was low. While it could extend the scale, its noise
performance dramatically increased the uncertainties in the UV and the NIR spectral regions
because of the low flux available on the comparator facilities (see the 1998 version of this
document [46] for more information). The UV responsivity scale uncertainty was improved by
calibrating the    UV WS at the NIST Synchrotron Ultraviolet Radiation Facility (SURF III) with
an ACR-monochromator system [47, 48]. The NIR responsivity scale uncertainty was reduced
by more than a factor of two by also calibrating the pyroelectric detector with the SURF ACR-
monochromator system [49].

                                                                 UV and NIR regions,
In order to reduce the overall uncertainties in the scale, especially in the
the   HACR was replaced by POWR, the newly designed cryogenic radiometer described in
Sec. 5.2,    and a new measurement protocol was developed with the L-1         ACR, the secondary
cryogenic radiometer. The cryogenic radiometers were installed in a new laser facility called the
Spectral Irradiance and Radiance Responsivity Calibrations using Uniform Sources (SIRCUS)
[27]. The SIRCUS facility has tunable laser sources that cover the range from about 200 nm to
over 5 [im. Installing the cryogenic radiometers in the tunable laser facility enables the spectral
radiant power responsivity of the transfer detectors to be measured against the primary and
secondary standard cryogenic radiometers at numerous wavelengths spanning the range from the
UV to the NIR, instead of a few discrete laser lines in the visible. With access to these laser
systems, the physical model is no longer used to derive the responsivity scale. Instead, a curve
fit is   used to interpolate between the data points.




                                                    32


A practical means of disseminating the optical power scale to customers is to first transfer the
scale from a cryogenic radiometer in SIRCUS to working standard detectors used in the UV and
Vis/NIR SCFs. This transfer of scale requires the use of a detector that can be calibrated at the
lowest possible uncertainty by the cryogenic radiometer and yet operate at the flux levels
available with the lamp-monochromator sources to calibrate the working standards of the UV
and VIS/NIR SCF. The transfer standards are a set of three types of photodiodes that, in
combination, covers the wavelength range from 200 nm to 1 800 nm.


In the wavelength range from 350 nm to 950 nm, two silicon photodiode trap detectors are used.
The trap detectors have excellent stability, spatial responsivity uniformity, linearity, low noise
performance [17, 24, 26], and no interference problem with laser emission. Figure 5.5 shows the
arrangement of the trap detectors using six windowless silicon photodiodes as the transfer
standard detectors. Such a trap configuration makes its responsivity independent from surface
reflectance, thus providing excellent spatial uniformity and long-term stability.




       Figure 5.5. Trap detector arrangement of photodiodes maximizes the collection
       of the optical beam by reducing reflection losses [26].


A UV trap detector has been built at NIST, but its FOV is smaller than the f5 beam from the UV
SCF monochromator system. The NIR photodiodes presently available are smaller in size than
                                  UV spectral regions. These NIR photodiodes in a trap
those available for the visible and
detector arrangement would have a FOV smaller than the fl9 Vis/NIR SCF monochromator
system beam.

The first step in the spectral responsivity scale determination is to transfer the specfral power
responsivity scale from the cryogenic radiometer to the transfer standards. Figure 5.6 shows a
diagram of the setup used to transfer the scale from the cryogenic radiometer to the transfer
detectors using the substitution method. For the lowest possible measurement uncertainty, the
cryogenic radiometer requires a monochromatic, collimated, intensity stabilized, laser beam. In
this optical system, the combination of a laser intensity stabilizer that alters the beam
transmission through a liquid crystal device and a remote beam monitor that is located




                                                33


downstream on the beam path controls the laser beam intensity to better than 0.01          over the          %
duration of the measurement. The laser beam is then sent through the combination of a pinhole
to create an Airy diffraction pattern, a variable aperture to reduce the scatter, and two spherical
mirrors to collimate the beam. This creates a low scatter, collimated laser beam that can be
completely collected by both the transfer standard and cryogenic radiometer. In the direct
substitution method, both detectors are located in the same focal plane and translated into the
laser beam path. First the cryogenic radiometer which measures the laser beam's optical power,
then the transfer standard that also makes the same measurement.




                                                         DUT   1     DUT 2    DUT 3




                                             Polarizer
                                       ^ J

                                              eamsplitter




                   Monitor Detector
                                                         Spherical Mirrors and
                      For Stabilizer
                                                         Pinhole for Spatial
                                                         Filtering and CoUimation




                 Laser
                 Intensity
                 Stabilizer

                                                            Liquid Crystal for Controlling
                                                            Laser Beam Intensity




                                                                   Tunable Optical Parametric Oscillators:
                                                                     Frequency Doubled: 520 nm to 660 nm
                                                                     Fundamental: 1040 nm to 1660 nm




                                                                   Tunable Ti:Sapphire Lasers:
                                                                     Fundamental: 680 nm to 1040 rm
                                                                     Doubled: 350 nm to 500 nm
                                                   <7               Tripled: 240 nmto 330 nm
                                                                    Quadrupled: 210 nm to 240 nm



       Figure 5.6.       Optical configuration for the calibration of the transfer standards
       with the cryogenic radiometer at the SIRCUS facility.




                                                            34


                                                   -                          -                       -



Two silicon trap detectors (Vis Trap), two germanium photodiode transfer standards (Ge TS)
that   were temperature-controlled at -30 °C, two indium gallium arsenide photodiode transfer
standards (IGA TS), temperature-controlled to 25 °, several                                                                          UV transfer standards, and UV trap
detectors have been measured by the cryogenic radiometer.                                                                            The UV detectors were calibration
from 210 nm to 400 nm. The Vis Trap detectors were calibrated from 325 nm to 950 nm. The
Ge TS were calibrated from 850 nm to 1650 nm and the IGA TS were caHbrated from 700 nm to
1 800 nm.  The spectral power responsivity scale realization is based on laser measurements on
SIRCUS at the wavelengths shown in Figure 5.7. Because the SIRCUS calibration did not set
the laser wavelengths at exact 5 nm intervals, the spectral responsivity data was interpolated
using a modified cubic-spline fit to the 5 nm intervals used in the SCF measurements.

                     Laser Wavelengths Measured at SIRCUS to Calibrate the Transfer Standards




                      0.0    I   ---- ----- -- --
                                  I   I   I    i    '   I   I    I    I   '    '    ^    '   I    '-I     '   '   '    I     '   '    I    I     I    I   I    I     >   I   2su

                            200               400               600                800             1000               1200                1400                1600           1800

                                                                                        Wavelength [nm]


         Figure 5.7. SIRCUS laser wavelengths used to calibrate the transfer standards. The
         data points indicate the wavelengths used for calibrating the (a)                                                                                         UV TS, (b) Vis Trap,
         (c)   Ge TS, and (d) IGA TS.

5.4      Calibration of the Working Standards

Working standards are those used to calibrate customer's detectors routinely at the SCFs. Three
sets of working standards are used; one set each for the UV, Visible, and NIR regions. These
detectors are measured against the appropriate transfer standards at the SCF using the
measurement setup and procedure described in Sec. 6.1 or on another NIST facility, such as
SIRCUS. A computer program is used to determine the center of the active area for each
detector. The measurements are then taken at this position. The working and transfer standards
are operated unbiased (the photovoltaic or short circuit mode) and the signals are measured with
calibrated transimpedance amplifiers and DVMs. The amplifier gain for both the working and
transfer standards is typically set to 1 0^ V/A.


The    spectral   responsivity                 is       found using                              eq. (3.27)                where                     55=^,' the transfer standard
responsivity determined from the cryogenic radiometer measurements.       The spectral responsivity
of each working standard                      ismean of the measurements against two transfer
                                                        the weighted
standards.     Where the weighting constants are the inverse of a combination of the within TS and



                                                                                                 35


between TS components of variance [50]. That is, the weighting includes both the statistical
uncertainty of the comparison with a TS but also the variation between each TS to account for
such things as drift during the measurement or (long-term) drift between the TS. The optical
power used for these measurements is on the order of 1 p.W or less as shown in Figure 4.2.

5.4.1   Calibration of the Visible Si Working Standards (Vis WS)

The spectral power responsivities of the four visible working standards (Vis WS) were measured
in the Vis/NIR SCF using the Vis Traps and the Ge TS.          Sihcon trap detectors transfer the
calibration from 350 nm to 950 nm while temperature-controlled Ge TS transfer the scale to the
Vis WS from 955 nm to 1100 nm. Both Vis Traps and Ge TS were measured at SIRCUS in
varying step sizes against the L-1 ACR to determine the external quantum efficiencies. The
external quantum efficiency data was interpolated to 5 nm intervals and used to calculate the
spectral power responsivity scale for the transfer to the Vis/NIR SCF. The calibration chain for
the Vis WS is shown in Figure 5.8. Basing the calibration of the Vis WS on a combination of
transfer standards provides the lowest possible uncertainties over the entire wavelength range.
The uncertainties for the Vis WS are described in Sec. 7.3.1.



                                         Cryogenic Radiometer




                       Silicon Trap Detector               Ge Transfer Standard
                        350nmto950nm                       955 nm to 1 100 nm




                                             Silicon Visible   WS
                                             350nmto llOOnm


        Figure 5.8. The calibration chain for the visible working standards (Vis WS).


The responsivity of Vis WS was determined by averaging 3 independent scans against each Vis
Trap detector and Ge TS. That is, the WS was removed from the SCF and then realigned
between each scan. The resulting data from the two sets of transfer standards were combined to
create a single scale from 350   nm to   1   100 nm for the Vis WS.




                                                      36


5.4.2   Calibration of the Ultraviolet Working Standards (UV WS)

Two UV working standards (UV WS) were calibrated from 200 nm to 400 nm by a series of
measurements at the UV SCF, Vis/NIR SCF, SIRCUS, and SURF with various Si photodiode
UV transfer standards and trap detectors.  The UV WS were calibrated with a Vis Trap at the
Vis/NIR SCF from 405 nm to 500 nm. The combination of the UV transfer standards and the
Vis Trap provides the lowest uncertainties over the entire UV WS calibration range. The
calibration chain for the UV working standards is shown in Figure 5.9. The uncertainties on the
UV working standards are described in Sec. 7.3.3.

                                    Cryogenic Radiometer




                       UV Transfer Standards          Silicon Trap Detector
                         200 nm to 400 nm              405 nm to 500 nm




                                       Silicon   UV WS
                                     200 nm to 500 nm


        Figure 5.9. The calibration chain for the ultraviolet working standards (UV WS).


The responsivity of the UV WS was determined by an average of 3 independent scans against
each UV TS and Vis Trap. As with the Vis WS, each UV WS was removed from the SCF and
realigned between each scan. The resulting data from the transfer standards were combined to
create a single scale from 200 nm to 500 nm for the   UV WS.




                                                 37


5.4.3     Calibration of the Near-IR InGaAs Working Standards (IGA WS)

The IGA working standards (IGA WS) responsivities are determined on the Vis/NIR SCF using
the Vis  WS over the spectral region from 700 nm to 950 nm and the IGA TS from 955 nm to
1650 nm. The IGA TS were measured at the SIRCUS facility against a cryogenic radiometer in
varying step sizes from 700 nm to 1800 nm to determine the external quantum efficiencies. The
external quantum efficiency data was interpolated to 5 nm intervals and used to calculate the
spectral power responsivity scale for the transfer to the Vis/NIR SCF. The IGA TS were not
calibrated at enough wavelengths in the spectral region greater than 1650 nm to adequately
interpolate the responsivity due to the steep drop in the IGA responsivity in this spectral region.
The previous calibration of the IGA WS was used between 1655 nm and 1800 nm (as described
below). This combination of the Vis WS and the InGaAs TS provided the lowest uncertainties
over the entire IGA working standards responsivity range.          Figure 5.10 shows the NIR
measurement chain and the measurement uncertainties are described in Sec. 7.3.2.



                                      Cryogenic Radiometer




                        Silicon Trap Detector        InGaAs Transfer Standard
                         350 nm to 950 nm               955 nm to 1650 nm



                                        t
                         Sihcon Visible WS                   Pyroelectric (1999)
                         700 nm to 950 nm                   1655 nm to 1800 nm




                                            InGaAs WS
                                       700 nm to 1800 nm



          Figure 5.10. The calibration chain for the InGaAs working standards (IGA WS).


The scale transfer of the IGA  WS
                              was determined by averaging 3 independent scans against the
Vis WS and the IGA TS. Each IGA WS was removed from the SCF and realigned between each
scan. The resulting data from the two sets of standards were combined to create a single scale
from 700 nm to 1 650 nm for the IGA WS

Until 1999, a slightly different cahbration   method was used. The scale in the 1650 nm to
1800 nm spectral region is still based on this method at the time of this publication. The IGA
WS responsivities were determined at the Vis/NIR SCF using a Vis Trap over the spectral region



                                                38


from 700 nm to 920 nm and a pyroelectric detector from 925 nm to 1800 nm.            This calibration
occurred before the     POWR cryogenic radiometer was operational.           The previous primary
cryogenic radiometer, HACR, was used to calibrate the Vis Trap.          The relative responsivity of
the pyroelectric   detectorwas measured from 700 nm to ISOOnm with the SURF ACR-
monochromator system [49]. The relative responsivity of the IGA WS was measured with the
pyroelectric detector from 700 nm to ISOOnm on the Vis/NIR SCF.           The IGA WS relative
responsivity was scaled to the calibrated power responsivity from 700 nm to 920 nm. This
combination gave the lowest transfer uncertainty. Figure 5.1 1 shows the 1999 NIR measurement
chain.




                        Cryogenic Radiometer                     SURF ASR



                        Silicon Trap Detector                  Pyroelectric TS
                         700 nm to 920 nm                    925 nm to 1800 nm



                                     3          InGaAs WS
                                             700nmto 1800 nm


         Figure 5.11.   The 1999 calibration chain for the InGaAs working standards (IGA
         WS).


The scale transfer of the IGA WS was determined by averaging 3 independent scans against each
Vis Trap and the pyroelectric detector. Each IGA WS was removed from the SCF and realigned
between each scan. The resulting data from the two sets of transfer standards were combined to
create a single scale from 700   nm to   1   800 nm for the IGA WS.




                                                     39


                                                                                                     A




6.         Calibration Procedures and Computer Automation

6.1        Spectral Radiant Power Responsivity

This section describes the spectral radiant power responsivity measurement procedures for both
the    UV SCF and Vis/NIR SCF.    These correspond to Service ID numbers 3907 IC through
39078C.   The primary operational difference between the two SCFs is that the UV SCF can
accommodate one test detector per responsivity measurement run while the Vis/NIR SCF can
measure two test detectors. The responsivity spatial uniformity for new photodiodes, which is
included in 3907 IC, 39073C, and 39077C, is also measured as described in Sec. 6.2.


6.1.1      Calibration Procedures

New photodiodes are visually inspected for defects and placed in the specially designed
mounting fixtures described in Sec. 9.4. Each photodiode has a serial number engraved on the
mount. The photodiode dynamic impedance (shunt resistance) is measured with an HP 4 145
I-V plotter to confirm the manufacturer's specification. [Note: The shunt resistance of the
photodiode needs to be about 1 000 times greater than the input impedance of the transimpedance
amplifier for it not to deviate from linear operation [26, 39]. For the transimpedance amplifier
circuit typically used with the SCFs, the open-loop gain of the op-amp is 10 and an amplifier
gain (determined by the feedback resistor) of 10 is used, thus giving an input impedance of
Gamp/Goi = 1 Q. Thus the photodiode shunt resistance must be greater than 10 kQ for a non-
linearity in the current-to-voltage conversion of less than 0.01 %.]       If needed, the diode window
is    cleaned^ with lens tissue and spectral-grade acetone before any optical measurements are
made.  Methanol can be used immediately after acetone when cleaning optics to get rid of any
acetone residue or a mixture of methanol/acetone is sometimes used [51]. Ethanol has also been
used by others to clean photodiodes and optical windows [30].

The spectral responsivity is determined by substitution with two working standards using the
"substitution method with monitor" described in Sec. 3.2.3. The two working standards are
selected from a randomly generated weekly schedule. The test detector(s) and working standard
detectors are aligned perpendicular to the optical axis by using the He-Ne laser as the
monochromator source and retroreflecting the He-Ne beam back onto itself. The appropriate
broadband source used for the measurement is chosen and the detector positioned at the focal
plane of the SCF exit optics.          A computer program automatically centers the active area of each
detector to the optical axis.


The      typical comparisonmeasurement consists of scanning the monochromator through the
desired spectral range at wavelength intervals of 5 nm for each detector.The test detector(s) and
Vis WS are operated unbiased (the photovoltaic or short-circuit mode) and the signals are
measured with calibrated transimpedance amplifiers and DVMs. Figure 4.2 shows that the
optical power used for these measurements is typically less than 1 jiW.      The test-to-monitor
(Eq. (3.23)) and working standard-to-monitor (Eq. (3.24)) ratio data are stored on the computer
for later analysis to determine the spectral responsivity. The standard deviation of the test (or




     Cleaning a photodiode can change its responsivity.




                                                          40


working standard) and monitor detector ratios is less than either individual signal standard
deviation. This is the result of simultaneously sampling both the test (or working standard) and
monitor detector in a beam with small fluctuations in power level. Examples of the typical
signals from a Hamamatsu S1337 and the monitor photodiode are shown in Figure 6.1. Also
shown are the signal ratios and the relative standard deviations of each signal and ratio. Figure
6.1 shows the ratio relative standard deviation is lower than either individual signal standard
deviation.




                      300      400     500     600        700    800     900        1000    1100

                                                Wavelength [nm]


        Figure 6.1. Typical signals from Hamamatsu S1337 and monitor photodiodes.


In Figure 6.1   all   curves are the means of 10 samples.       The relative standard deviations of the
SI 337 and monitor signals are shown respectively as open squares and triangles in the shaded
area.   The   relative      standard deviations of the ratios are      shown   as   openand for
                                                                                           circles
measurements above 400 nm are lower than the individual signal standard deviations. Note:
The SI 337 and monitor signal standard deviation curves are nearly indistinguishable because the
source noise rather than detector noise dominates the measurement.

The laboratory environment (temperature and humidity) is monitored and recorded at the start of
each scan. This data is not used to correct the measurement results. The temperature of
detectors that have temperature sensors built into their housings can also be recorded. The
average temperature during the measurements is reported.

The spectral responsivity is determined by using Eq. (3.27) for each test and working standard
detector spectral scan combination. The reported spectral responsivity of the test detector is the
weighted mean [50] of all the scans with both working standard detectors. Examples of typical
photodiode spectral responsivities are shown in Figure 6.2.




                                                     41


                                                                                                                                                -               r




                    T   - - - - -- - - - - - - - - - - - - - - - - - - - - - - -
                         I   I    I    I   I   1    I    I   I   I    I    I   I   I    I     I   I   I    I     I   I   I    I     I   I   I



                                                                                                                                                    \
                                                                                                                                                        I   I




              200                400               600               800               1000               1200               1400               1600                1800

                                                                          Wavelength [nm]

        Figure 6.2. Spectral responsivities of typical Si, InGaAs, and Ge photodiodes.


6.1.2   Quantum Efficiency

The quantum efficiency is the photon-to-electron conversion efficiency of a photoelectric
detector.  The quantum efficiency of a detector is often required for particular applications.
There is a simple calculation to convert spectral responsivity [AAV] to external quantum
efficiency. The external quantum efficiency, rjext, is given by [13, 24]:




where / is the photocurrent (output current minus the dark output), h is Planck's constant, c is the
velocity of light, 0 is the input radiant flux (power), n is the index of refraction of air, e is the
elementary electronic charge, and X is the spectral wavelength (in air). Substituting for the
constants h, c, n, and e gives:



                                 77extW = 1239.48x^1^ = 1239.48x^                                                             ,                                            (6-2)



where s{X) = i{X)l0{X) is the spectral responsivity [AAV], and for convenience, X is in nm.
Examples of typical photodiode EQEs are shown in Figure 6.3.




                                                                                   42


6.2       Spatial Uniformity

This section describes the procedures used in NIST Service ID numbers 3907 IC, 39073C,
39077C, and 3908 IS to determine the responsivity spatial uniformity of detectors. The spatial
uniformity measurement procedures are the same for both the     UV
                                                                 SCF and Vis/NIR SCF. The
major difference between the two is the beam size. The UV SCF beam diameter is 1.5      mm and
the Vis/NIR SCF beam diameter is 1.1 mm as described in sections 4.1 and 4.2. Also, only one
detector can be measured at a time in the UV SCF while all four detector positions can be used
in the Vis/NIR SCF for spatial uniformity measurements since no working standard detector is
needed.

The spatial uniformity is measured for all photodiodes issued from NIST, at 350 nm for the OSI
Optoelectronics UV-100 photodiodes (3907 IC), at 500 nm for the Hamamatsu S2281
photodiodes (for 39073C and 39077C). UV-100 photodiodes are not issued if the responsivity
nonuniformity (i.e., slope) is greater than 1% over the active area or greater than 0.5 % within
the center 50   % of the active area or if a discontinuity (a peak or valley) in the responsivity
greater than    0.5% is found within the center 90% of the active area.      Hamamatsu S2281
photodiodes are not issued if the nonuniformity is greater than 0.5   % over the active area or
               % within the center 50 % of the active area or if a discontinuity greater than
greater than 0.25
0.25 % found within the center 90 % of the active area.
          is



In the early 1990's, it was found that many silicon photodiodes have a significant change in the
uniformity as a function of wavelength, particularly as the wavelength approached the bandgap
(llOOnm).    Nonuniformity is due to inhomogeneity in the photodiode material - t>^pically
inhomogeneity in surface recombination centers at shorter wavelengths [52, 53] and bulk
recombination centers at longer wavelengths [54]. The nonuniformity near the bandgap has also
been related to the nonuniformity of the bonding material's reflectance [55]. Because the




                                                43


semiconductor is almost transparent near the bandgap, changes in the spatial reflectivity of the
bonding material affect the amount of light reflected and therefore the responsivity of the
photodiode.

Since 1993, the uniformity of the        S1337-1010BQ and the S2281 diodes are also measured at
1000 nm [56].    Photodiodes are not issued if the nonuniformity is greater than 1               % over the
active area or greater than 0.5         %
                                     within the center 50        %
                                                              of the active area.                 Also, if a
discontinuity greater than 0.5    %
                                is found within the center 90     %
                                                               of the active area.

S1337-1010BQ and S2281 photodiodes with a significant change in uniformity between 500 nm
and 1000 nm are seen less frequently in recently manufactured diodes. Diodes issued by NIST
prior to the discovery of this effect in 1993 were not measured at 1000 nm.                When these diodes
are resubmitted for      measurement (39074S),      the uniformity     is   checked   at   1000 nm; and the
customer is notified if a significant nonuniformity is found.

6.2.1   Measurement Method and Calibration Procedure

The detectors are aligned as described in Sec. 6.1.1. The typical measurement consists of setting
the monochromator to the desired wavelength and scanning a 12               mm x 12 mm area in 0.5 mm
steps, for a   1   cm" test detector.   The test detector is operated unbiased (the photovoltaic or
short-circuit mode); and the signal is measured with a calibrated transimpedance amplifier and a
DVM. The typical amplifier gain for the test detector is 10^ V/A. Figure 4.2 shows the optical
power for these measurements is typically less than 1 |liW. The test to monitor (Eq. (3.23)) ratio
data is stored on the computer for later analysis.


The scans are always in the same horizontal direction; and the vertical direction is reversed in a
"raster" scan, starting in the upper left comer moving to the lower right comer of the photodiode.
The scan is large enough for the beam to move completely off of the active area (or onto an
aperture). Scanning horizontally in only one direction puts the stage drive against the same side
of the drive screw. For the vertical, gravity keeps the stage always against the same side of the
screw. This reduces hysteresis in the movement of the stages.


The laboratory environment (temperature and humidity)             is    monitored and recorded        at the
beginning and end of each scan.         This data is not used to correct the measurement results. The
temperature detectors that have temperature sensors built into their housings can also be
recorded.   The average temperature during the measurements is reported.

The test to monitor detector ratios are normalized to the mean of the center ratios. The reported
spatial uniformity figure is constmcted from these normalized ratios.      Figure 6.4 shows the
spatial uniformities of the central portion of typical Hamamatsu S 1337-1 01 OBQ and S2281
photodiodes at 500 nm and 1000 nm. Similar spatial uniformity scans are shown in Figure 6.5a
for UV-100 at 350 nm and Figure 6.5b, c, and d for Judson EG&G thermoelectrically cooled Ge
photodiodes at 1000 nm, 1500 rmi, and 1600 nm, respectively.




                                                    44


                     X [mm]                                        X [mm]


   (a) Hamamatsu SI 337 at 500 nm.                 (b) Hamamatsu SI 337 at 1000 nm.




                     X [mm]                                        X [mm]


   (c) Hamamatsu S2281 at 500 nm.                  (d) Hamamatsu S2281 at   1000 nm.

Figure   6.4.   Spatial   uniformities   of typical Hamamatsu SI 337 and S2281
photodiodes. The responsivities are normalized to the center values.




                                          45


                                X [mm]                                           X [mm]
        (a) OSI Optoelectronics UV-100 at 350 nm.
                                                           (b)   EG&G Judson TE Ge at 1000 nm.




                               ^-   L"^J                                        X [mm]
          (c)   EG&G Judson TE Ge at 1500 nm.              (d)   EG&G Judson TE Ge at 1600
        Figure    6.5.   Spatial uniformities of typical OSI Optoelectronics UV-100 and
        EG&G Judson Ge photodiodes.         The responsivities are normalized to the center
        values.



6.2.2   Limitations

The size of the active area to be measured has to be significantly
                                                                        larger than the beam size to
avoid the edges of the active area or aperture in front of
                                                             the detector.   Also the spatial shape of
the optical beam is assumed constant during the
                                                  measurement.




                                                 46


6.3     Computer Automation

This section describes the computer automation of the  UV and Vis/NIR comparator facihties.
The automated equipment and computer software used for typical measurements are briefly
described. The operation of the spectral comparator facilities would not be practical without a
high degree of computer automation.

6.3.1   Computer Automated Equipment

A block diagram of the computer controlled equipment for the Vis/NIR SCF is shown in Figure
6.6.  All of the equipment is controlled by one computer via an IEEE-488 (GPIB) bus. This
computer stores all of the data and the analyzed responsivity files. A local area network (LAN)
cormects this computer with other computers which are used for data analysis, writing test
reports, and calibration related file backups; allowing the SCF control computer to be dedicated
to taking measurements.     Daily backups of the data files are made to an external hard drive
connected to the SCF control computer.

Several key components of the SCFs are controlled by commercial servo motor controllers: the
horizontal and vertical (x,y) translation stages, source section, and the rotary stage in the   UV
SCF.  The wavelength drive of the Cary-14 monochromator used with the Vis/NIR SCF was
modified and is also driven by a computer controlled servo motor with an absolute encoder
mounted on the wavelength drive shaft.

All of the DVMs, lock-in amplifiers, and multiplexers are computer controlled.      A digital I/O
module addressed over the IEEE-488 bus signals the shutter controllers to open or close.         A
commercial laboratory environmental monitor records the laboratory and enclosure temperature
and humidity.    Some test (customer) detectors have temperature monitoring circuitry that
produces a voltage signal or resistance proportional to their temperature. These signals can also
be multiplexed via computer control to the DVM. The WS temperature controllers are also
computer controlled via the IEEE 488 bus.

The UV SCF equipment and computer control is very similar to the Vis/NIR. The only
differences are in the monochromator wavelength control and the translation of the detectors into
the optical beam. The UV monochromator wavelength drive did not require any modification to
be computer controlled and as mentioned, the UV SCF uses a rotary stage to move the detectors
and only one detector has automated horizontal and vertical (x,y) translation stages.




                                               47


                                                                    -


                                                                                           InGaAs
                                             TE
i                                            Temperature
                                                                                           Wo rking Standards
                                             Controller


                                                                    Amplifiers

                                                    DVM
                                                      T                                   Working Standard
            Test Reports
                                             j
                                                 Multiplexer                              & Test Detectors
             Computer
                                                                                             Temperature
                                                                                             Monitoring
                                                                                             Inputs

                                                    DVM              <1
                                                                     Monitor                  Silicon Monitor
                                                 Monitor TE          Amplifier
                                                 Temperature

         Instrument Control                      Controller

          and Data Strqage                                                               Germanium Monitor
             Computer         CQ                                                X-Y            i
                              00
                              oo
                                                                    - Translation
                                                                        I




                              W
                               I


                                                                        ^Stages
                              W                                                                I




                              W                                                 Wavelength!
                                                                                Drive          i




                                                                        j
                                                                                Source
                                                                '

                                                                        l
                                                                                Selection
                                                                                Drive
           Data Analysis
                                                                                Laboratory
          and File Backup                                                   I
                                                                                               |




                                                                                Temperature
             Computer
                                                                                & Humidity     j



                                                                                               j



                                                 Environment                \   Sensor         I




                                                 Monitor
                                                                                Enclosure      |




                                                                                Temperature    J




                                                                        Lsensor.


                                                                                Shutter
                                                  Digital I/O
                                                                                Controller

                                                                                                      Shutter

                                                 Wavelength                     Wavelength     I




                                                 Display                        Encoder        j




    Figure 6.6. Vis/NIR SCF computer control block diagram.




                                        48


6.3.2    Computer Calibration Programs

SCF Setup Program

This program performs three functions: initiahze the SCF instruments, ahgn the test and working
standard   (WS)      detectors,   and verify the signal levels from the detectors before      starting
measurements.        The operator uses this program interactively, via the front panel controls and a
joystick to control the translation stages, to align  new detectors in the SCF. This program
updates a file that contains the detector names and translation stage (jc,^) positions used by other
computer programs.

Spectral Power Scanning Program

This program takes data from one to four detectors (test and working standard detectors), stores
the data on hard disk, and prints the results.    The analysis program can be set to automatically
run when the measurements finish.         The operator sets several detector parameters such as the
time constant, amplifier gain, whether to use a detector (position), and whether the detector is a
working standard.        Other operator inputs are the spectral range   start   and stop wavelengths,
                 number of samples at each wavelength, number of (repeat) scans for the
spectral step size,
measurement, and which SCF source to use. The operator can also input specific comments
about the measurement.

After the parameters have been entered, the program positions the first detector into the beam
and starts taking data. The program determines the test (measurement) number and creates
unique filenames for each detector using this number and the detector's name entered in the SCF
setup program.    The program updates the computer display with the current scan number, the
detector name and position for the current measurement, filename, and the file pathname. The
program also graphs the test detector to monitor ratio (Eq. (3.23)), the working standard detector
to monitor ratio (Eq. (3.24)), and the percent standard deviation of the ratios. The program saves
the "raw" ratio data files on the hard disk after each detector spectral scan. After completion of
the measurement, records are printed of the operator inputs and graphs of the detector to monitor
ratios and the percent standard deviation of the ratios.


Spectral Power Responsivitv Calculation Program

This program calculates the spectral power responsivity for the test detector.         The results are
stored on the hard disk and the responsivity and relative measurement uncertainty data are
printed as graphs, along with the detector filenames, and control settings.       The inputs to the
program are the test and working standard detector "raw" ratio data    filenames, working standard
reference (calibration) data filename, and the selection of the transimpedance amplifier used with
the test detector.


The gain range and detector position in the SCF are extracted fi*om the data files for the test and
working standard detectors. This is used to select the corrected (calibrated) gain factor for the
appropriate NIST amplifier. For detectors with internal amplifiers the gain range is multiplied
by the customer supplied amplifier gain correction factor to determine the corrected gain factor,
or a factor of 1.0 is used if no amplifier gain correcfion is supplied,. Next, the program reads and
formats the ratio data files and the working standard reference data file. The program determines




                                                   49


the responsivity for a test detector by using Eq. (3.27) for each spectral scan combination of test
detector and working standard. Then, if more than one spectral scan was taken, a weighted mean
is             Where the weighting constants are the inverse of a combination of the within TS
     calculated.
and between TS components of variance. The uncertainty for the weighted average is also
calculated as the inverse of the square root of the sum of the weights [50].


Spatial Scanning Program


This program spatially scans the SCF beam across the active area of the detector by using the x,y
                                           The data is stored on hard disk, and the measurement
translation stages to translate the detector.
results are printed when the program finishes execution. One detector in the UV SCF and up to
four detectors in the Vis/NIR SCF can be measured at one time. The measurements can be
programmed to repeat at different wavelengths.

The program inputs are the scan wavelength, number of samples at each data point, detector
parameters such as the time constant and amplifier gain, whether to use a detector (position), and
operator comments. Also input are the spatial scan horizontal (x) and vertical (y) dimensions and
step sizes.   The program determines the test number and creates a unique test filename with the
test number, detector name, and wavelength.


The program moves the detector to the first x and v position and takes the detector-to-monitor
signal ratio measurement (Eq. (3.23)). The program scans the detector from top to bottom and
left to right. That is, the x,y movement is from the top left to the bottom right (or top right
depending on the number of columns measured).          The program displays a quasi three
dimensional graph of the signal ratios.




                                                50


7.      Uncertainty Evaluation

The uncertainty evaluation      for       the   detector       spectral   power responsivity measurements         is

explained in this section.     First the uncertainty              is   evaluated for the measurement equation
developed in Sec. 3.     In addition to the uncertainty terms that come directly from the
measurement equation there are terms due to the wavelength uncertainty of the monochromator,
long-term stability of the working standards, and the assumptions and approximations made
during the development of the measurement equation. Second, the uncertainty for each group of
working standards and the transfer to customer detectors is given in detail. The uncertainty
analysis follows the method outlined in Refs. [7, 8, 57].                 A general discussion of the sources of
error in radiometry can be found in Refs. [58, 59].               A detailed explanation of the evaluation and
expression of measurement uncertainty in radiometry is given in Refs. [60, 61].


       Note: The uncertainty evaluation described in this section was prepared before the
       pubhcation of Ref. [61] and thus differs somewhat from the analysis described
       there. In the future, the uncertainty evaluation will follow Ref. [61].


7.1    Uncertainty Calculation from the Measurement Equation

In general, a measurement result y can be expressed as a functional relationship                   / of N input
quantities x, given by,


                                          y = f(x^,x,,...,Xj^).                                                (7.1)


If the input quantities are not correlated, the combined standard uncertainty udy) is given by the
law of propagation of uncertainty as the following sum,



                                                                                                               (7.2)
                                                  ,=1   ^dx.


where the partial derivatives df/dxi are the sensitivity coefficients and w(x,) are the standard
uncertainties of each input jc,. This method is also called the root-sum-of-squares or "RSS"
method.

When the functional relationship involves products and quotients, as the measurement equation
described   in      document, the
                 this                       relative     combined standard uncertainty         iic(y)/y   is   more
convenient, and is given by



                                      =     .{y)_
                             c,relW                                                                            (7.3)
                                            y

where {\lyy{df/dxi) is the relative sensitivity coefficient. The expanded uncertainty U is obtained
by multiplying udy) by a coverage factor k.




                                                           51


                                                                                                    (7.4)


where k is chosen on the basis of the level of confidence desired. Replacing udy) with the
relative combined standard uncertainty Mc,rei(y) gives the relative expanded uncertainty Urd=U/y.
The coverage factor k = 2 is used in this document following the NIST policy [9] so that the
interval defined by f/has a level of confidence of approximately 95 %.


The uncertainty uo(sx) in the test detector spectral responsivity, calculated from the simplified
measurement equafion (Eq. (3.27)), is considered.       The calculation is made by using the
propagation of standard uncertainty relationship in Eq. (7.2). The measurement equation for
spectral responsivity, Sy^(X), is:



                                                                                                    (7.5)




The responsivity uncertainty of the test detector at a single wavelength uq{sx) is:

                                                  A2
                                       ds
                                                       +                     +
                                       dR
                                                                                                    (7.6)

                                                                   ds
                                                                                 V
                                       +                       +        ^-u{sj
                                                                   ds.
                                                           J


The relative uncertainty iiois^)/ s^ is:

                                                       \2


                                                                                      V   -^s   y

                 or                                                                                 (7.7)


                 «0,rel (^x )   = ^JKi(K )+ W;i(^s )+ "relte )+ «rel (<^x )+ «relk)

where u(Rx) is the standard deviation of the mean of i ratios of the test detector and the monitor,
u{Rs) is the standard deviation of the mean of / ratios of the standard detector and the monitor,
u(Gs) is the standard detector amplifier gain uncertainty, w(Gx) is the test detector amplifier gain
uncertainty, u(ss) is the standard detector uncertainty, and i is the number of ratio measurements
taken.    The quantities u(Rx) and iiiRs) are measurement noise.

The standard detector uncertainty, u(ss), is determined previously by the absolute cryogenic
radiometer transfer measurements.     The amplifier gains, Gs and Gx, are calibrated using a
precision current source and DVM. The amplifier gain uncertainties, u{Gs) and w(Gx), are the
RSS of the uncertainties from the precision current source and DVM.

The         two terms contribute uncertainty due to the measurement statistics (Type A
         first

uncertainties). The remaining terms are Type B uncertainties. If more than one scan is taken for




                                                                   52


a   measurement, then a weighted mean, is calculated.             Where the weighting constants are the
inverse of a combination of the within scan and between scan components of variance.               The
uncertainty for the weighted average is also calculated as the inverse of the square root of the
sum of the weights [50]. The uncertainty for the weighted mean is an indication of the
measurement repeatability. Repeated scans are used when the test detector exhibits short-term
drift.



Note that Eq. (3.27) is simplified with assumptions that several measurement conditions are
ideal.   In real world detector measurements, additional uncertainty components from the
characteristics of the detector being measured and the measurement facility (discussed in the
next section) should be considered. Extending Eq. (7.7) and assuming that these additional
uncertainty contributions, wi,rei(^x), H2je\(sx), U3,Td{sx),-.- are not correlated, the relative combined
standard uncertainty, Wc,rei('?x), of the test detector spectral responsivity is given by:




7.2         Uncertainty Components in Test Detector Calibration

The uncertainty components not discussed in the previous section include 1) the wavelength
scale uncertainty in the monochromator, 2) effect of the monochromator bandpass, 3) ambient
temperature effects on the detectors, 4) long-term stability of working standards, 5) measurement
reproducibility, 6) uncertainty in the      DVMs' calibration, 7) spectral stray-light and 8) other
factors not considered significant.    All the uncertainty components, including those discussed in
Sec. 7.1 based on the measurement equation, are listed in Table 7.1.


            Table 7.1 Uncertainty components in photodetector calibration

      Symbol             Type      Component of uncertainty
       "rel(^s)           B        Uncertainty of the working standard detector

      Wrel(^x)            A        Noise in the test-to-monitor ratio
                          A        Noise in the standard-to-monitor ratio
      Wrel(<Jx)           B        Amplifier gain for test detector

      Wrel((js)           B        Amplifier gain for standard detector

      Wl,rel(^x)          B        Wavelength scale uncertainty of monochromator
      "2,rel(-Sx)         B        Effect of bandpass of monochromator

      "3,rel('S'x)        B        Ambient temperature of detectors
      "4,rel('S'x)        B        Long-term stabihty of the working standards
                          A        Measurement reproducibihty
      W6,rel(>^x)         B        Calibration of   DVMs used to measure Rx and Rj
      W7,rel(5x)          B        Spectral stray-light effect

                          A        Other components (spatial nonunifonnit}' of responsivity, etc.)


The first five components were discussed in Sec. 7.1. Each of the components uijei{sx) to us,
Te[{sx) is discussed below and is evaluated in sections 7.3 and 7.4.




                                                       53


7.2.1     Wavelength Uncertainty of the Monochromator

The wavelength scale of both SCF monochromators is calibrated annually by using several laser
and spectral-line discharge lamp lines, and a correction curve is fitted. There are residual errors
(typically less than 0.1 nm) after the wavelength scale is corrected.       Random shifts in the
wavelength scale due to the scanning mechanism and drift of the scale over time are negligible
compared to the residual scale errors.

The uncertainty in the measured spectral responsivity due to an uncertainty component is called
an uncertainty contribution.  The uncertainty contribution due to wavelength uncertainty is
proportional to the slope of the ratio of the test to monitor and standard to monitor signal ratios,
drx/di, where r(/l) = R^{?i)/Rs(^) and drJdA is the sensitivity coefficient.   The relative uncertainty
contribution u\je\(Sx) is calculated as the product of the sensitivity coefficient and the standard
uncertainty u{X) of the wavelength,



                           .
                               ^..,(^U)) =   ^^^^H^--^-W,                                         (7.9)




where r^(M) is the signal ratio at the ith wavelength point, r^(li+\) is at the next measurement
point, separated by scanning interval Ai.


The wavelength errors tend to cancel out if the test detector and the standard detector are the
same type, having nearly identical relative spectral responsivity curves (Rx{^) ~ Rs(^))- Thus,
this    uncertainty normally insignificant for typical photodiode measurements, except in
                      is

wavelength regions where responsivity curve sharply rises or drops near the bandgap. This error
can also be significant for filtered detectors, radiometers, and photometers, which tend to have
steep slopes in the responsivity curve and/or sharp cut-on and cut-off regions.


Also, it should be noted that wavelength errors also occur if the bandpass of the monochromator
isasymmetric and if the wavelength calibration is done using the peak of the bandpass. The
SCFs do not have this error, because the monochromators' bandpasses have been verified as
symmetric and the centroid wavelength is used for wavelength calibration.

7.2.2     Effect of Bandpass


The bandpass of the monochromator can cause errors when the spectral responsivity curve is not
linear within the full-bandwidth of the bandpass, and can cause significant errors where spectral
responsivity curves change rapidly, e.g., near rising or falling parts of the curve, or at the peak or
valley of the curve.      The measured spectral responsivity is a convolution of the true spectral
responsivity and the normalized bandpass function.        At each wavelength point, the measured
responsivity ^'measC/l-o) is calculated as a product of the true spectral responsivity s{2.) and the
normalized bandpass function b{Xo- A), thus,


                           s^jA,)= \s{A)-b(A,-AydA      with   lb(A) = \.                       (7.10)



To estimate this error without knowing the true responsivity s(y{.), the measured responsivity data
is used as 5(/l) for an approximation. The spectral responsivity data is first interpolated to a 1 nm




                                                  54


interval, and the b(X) function (normally a triangular function) is also calculated at                              I   nm intervals
and normalized so that the sum of all b(?i) values is equal to 1, then a sum-product calculation is
performed as given in Eq. (7.10). The error due to the bandpass can be evaluated by looking at
the difference between 5meas(/l-) and s()l).


                                                       ^meas(^)-^(^)
                                      •B.rel                                                                                  (7.11)



In substitution measurements, this error also tends to cancel out if the test detector and standard
detector have similar spectral responsivity curves.                     In this case, the relative error for the test
detector eB,reitest(>^) and for the working standard detector £B,rei,std(/l) can be calculated, and the
substitution error eB,sub(>^) in the measured test detector is given by:


                                 3,sub('^)- ^B,rel,test ('^)        ^B.rel.std i'^ )
                                                                                       •                                      (7.12)


An example of a calculation of Eq. (7.12) for a UV photodiode for a triangular 4 nm bandpass
function is shown in Figure 7.1.


                  0.30                                                                                      0.16



                                                                                                            0.14
                  0.25

                                         (a)   UV Photodiode Spectral Responsivit> |AAV)                    0.12   .|


                  0.20
                                                  «- Scale                     \                                   S

             I
                                                                                                            0.10   %
                                                                                                                   o
                                                                                                                   u
              5   0.15   -
                                                                                                            0.08   i

                                                                                                            0.06
                                                                                                                   I
             i    0.10                                                                                             p
                                                                    (b) Bandpass Effect Error         --    0.04   I
                                                                                       Scale
                                                                                                                   55
                  0.05
                                                                                                            0.02



                  0.00                                                                                4^    0.00

                         200   250              300           350             400               450   500

                                                        Wavelength |nni]



       Figure 7.1. Error due to effect of bandpass for UV photodiode. The figure
       shows the (a) UV photodiode spectral responsivity [A/W] and (b) the bandpass
       effect error standard uncertainty contribution [%].



If a correction is not made for the bandpass error, the estimated error is converted to a standard
uncertainty using a rectangular distribution, thus.


                                     "2,re]fe)=%sub(^)/V3                                                                     (7.13)




                                                              55


7.2.3   Ambient Temperature

The responsivity temperature      coefficient   is   typically small   for   most detectors, but can be
significant depending on the type of detector and wavelength region, especially for wavelengths
near the bandgap of a semiconductor photodiode.             The ambient temperature inside the SCF
enclosures   is   recorded and the average value during a calibration           is   reported in the   NIST
calibradon report. The temperature variation in the enclosures is small during the measurements
(normally less than 0.5 °C). The temperature sensors have a small uncertainty, thus, altogether,
± 0.5 °C combined standard uncertainty is typically reported for the ambient temperature. Since
it is not possible to know in advance what the ambient temperature will be when the

customer uses a detector, a temperature coefficient uncertainty component is not included
in the customer detector uncertainty estimates.


The effect of ambient temperature changes for the UV WS and monitor is negligible in the
200 nm to 500 nm spectral region where calibrations are performed. The IGA WS and Ge
monitor are thermoelectrically temperature controlled, and thus their temperature does not
change.    Thus, the temperature effects are negligible for the UV and IGA WS and are not
listed in the uncertainty budgets.


For the Vis WS and monitor detector the ambient temperature effect is negligible for most of the
spectral range.    In the NIR spectral region (> 960 nm for the Hamamatsu SI 337 and S2281) the
temperature effect can be a significant uncertainty component.          For the Vis WS, the change in
temperature is estimated to be a maximum of 1 °C from the time the Vis               WS was calibrated to
the time (possibly months later) when a customer detector is calibrated.


7.2.4     Long-term Stability

The working standards are calibrated on a 12 to 18 month schedule, and the long-term stability
of their responsivities between recalibrations is critical for reliable calibration results. The
working standard long-term stability is evaluated by the change in spectral responsivity between
each calibration.    Stability data needs to be   accumulated over several calibrations to obtain an
accurate estimate of the stability.


For the Vis WS and monitor detector the temperature effect is less than the long-term uncertainty
for most of the spectral range. In the NIR spectral region (> 960 nm for the Hamamatsu SI 337
and S2281) the temperature effect may be larger than the stated long-term uncertainty.
However, mounting the silicon working standards in recently acquired temperature-controlled
fixtures is expected to reduce the temperature effect significantly, and should reduce the
uncertainty component for long-term stability in the NIR spectral region.


The long-term changes in the UV WS and the temperature controlled IGA WS are not affected
significantly by temperature variations.       The long-term uncertainty component is not
included in the customer detector uncertainty estimates. The customer should evaluate and
include the long-term uncertainty of their detector in their measurement uncertainty analysis.




                                                     56


    7.2.5    Measurement Reproducibility

    There is also a statistical uncertainty term (Type A) reflecting the reproducibility of the
    measurements (e.g., setting up the measurement again the next day). The uncertainty due to
    reproducibility includes day-to-day temperature and alignment variations.


    New detectors types (models) that have never been measured before by NIST are calibrated three
    times with the detectors being re-mounted and aligned for each measurement.               This produces
    three independent   measurements and the reproducibility component             is   the relative standard
    deviation of the three scans.


    7.2.6    DVM Uncertainty
    The values      and Rs are the ratios of signals which were taken simultaneously by two DVMs.
    One     DVM is used for both test detector and standard detector and the second DVM is used for

    the monitor, thus systematic errors normally cancel out unless the test detector and standard
    detector use different DVM   ranges for the same wavelengths (i.e., very different responsivities).
    Similarly, if the dark signal (shutter closed) and total signal (shutter open) use the same DVM
    range then the systematic errors cancel when the (net) signal is calculated.

    The stability of the two DVMs over the measurement time (typically 1 h) is of concern. The
    24 h "Percent of Reading" manufacturer specification is used in lieu of a stability specification to
    calculate the uncertainty. The    DVM
                                        uncertainty is typically found to be negligible (<0.01 %)
    compared to other components, and is not listed in the subsequent uncertainty budget.

    7.2.7    Spectral Stray-light

    In principle, stray-light in a double monochromator as used in the SCFs is normally negligible.
    To verify this, the stray-light error was estimated by using a simple model of a slit-scattering
    function of the double monochromator:


                                    Jl       for(A,-AA/2)<A<{A,+AA/2)
                        z{A,-A) = ^                                            .                       (7.14)
                                    [10      otherwise


    The AX is the in-band (bandpass) region of the monochromator and is set to 4 nm for the SCFs.
    The value of 1 0'^ is based on measurements taken with a portable tunable laser system where the
    laser was tuned over the in-band region at several wavelength settings of the monochromators.
    The measurements for the Vis/NIR SCF monochromator were very similar to measurements
    taken on an identical model monochromator [62].         These values are typical for a double
    monochromator.     From Eq. (3.7), the in-band signal Fib(Ao) of the detector at wavelength aq is
    given by:


                           VM-        Ai
                                         j^.(/l)-^,,e,(/^)T(i)-3(Ao-/l)-d/L,                           (7.15)

i




    where cPx.,rei(>^) is the relative spectral radiant flux entering the entrance slit of the
    monochromator, and t{X) is the spectral transmittance of the monochromator system. For
    simplicity, t{X) is assumed to be constant.




                                                         57


Similarly, from Eq. (3.10), the stray-light signal Ksl(^) of the detector is given by:


                                                                                                           (7.16)



The spectral integration is done over the entire region where the spectral responsivity is not zero
(to the extent the data is available). The relative error due to stray-light is then estimated by:



                                                          SL
                                                                                                           (7.17)
                                                          IB



This error also tends to be cancelled out if the test detector and standard detector have similar
responsivity curves.    The value from Eq. (7.17) gives the worst case. This error was calculated
for each type of working standard detector used with the SCFs and the spectrum of the quartz-
halogen lamp or the argon mini-arc. The error due to stray-light was found to be negligible in all
cases at any wavelength.  Because the errors were found to be negligible, this component is
not listed in the subsequent uncertainty budgets.

7.2.8     Other Components

Several other factors that could contribute uncertainty components were mentioned in Sec. 3.1.1
and are discussed here.           Stable detector responsivities are fundamental for detector-based
radiometry.    Detector responsivity stability has been the subject of several past and present
studies   [63-72];   and,   for    this   application,   short-term    instability   has   not been    observed.
Long-term stability has already been discussed. Effects of polarization have been studied and
found to be negligible for the typical situation, where the detectors are measured at normal
incidence to the optical axis (and the detector surfaces are isotropic).    The effect of the
converging beam angle on the reflectance (and transmittance) from the detector surface (and
window) is small compared to the variance of repeated measurements and is typically neglected.
Water condensation (onto the detector or window) and the effects of water absorption have not
been observed and are neglected. As mentioned earlier, diffraction and coherence effects are
neghgible for these comparator systems.

The responsivity     spatial      uniformity   is   typically   measured but not       explicitly   used   in    the
uncertainty analysis.   Since the same beam size and geometry is used for both the calibration of
the   WS detectors and the customer's detectors and the automatic alignment is very reproducible,
the spatial non-uniformity effects are negligible.             No estimate for the uncertainty component is
given for different beam sizes or geometries.             These could significantly add to the estimated
uncertainty given in this publication.


Similarly, the monochromator beam profile and shape have been measured, but are not explicitly
used in the uncertainty analysis, because they have negligible effect on the measurement.

Spatially (or geometrically) scattered light is light scattered out of the nominal monochromator
beam and is thought to be primarily due to imperfections in the optics. The spatially scattered
light cancels when the test and standard detectors are the same size or are large enough to collect
all   of the radiation from the monochromator over an area of uniform responsivity.                   This is the
typical measurement condition and thus the spatially scattered light is normally neglected.                     But,




                                                         58


occasionally, test detectors having a different size of the sensitive area are measured, in which
case, the  error due to the scattered light is considered.       As mentioned in Sec. 3.2.4, the
background signal voltage from the detector amplifier has been measured (beam blocked and
shutter open) and found to be negligibly different than the signal with the shutter closed.


The reflected beam from the test detector(s) and working standard detectors travels "backwards"
along the optical axis and is assumed to be scattered inside the monochromator. Any of the
reflected beam that returns to the detector is considered part of the geometrically scattered light
discussed above. The reflected beam from the monitor is not returned along the same path and is
diffusely scattered inside the enclosure on the other side of the baffle from the test detector and
working standard detectors.          It contributes to the   background radiation previously mentioned.

Effects of detector nonlinearity have been discussed in the literature [3, 36, 38, 54, 73-79].              The
detector    linearity     has   been measured        for   the   Hamamatsu SI 337-1 OlOBQ and         the   OSI
Optoelectronics UV-100 sihcon photodiodes and is discussed in Sec. 9.                       At the power levels
used for routine measurements, nonhnearity is not a consideration.

The frequency response of the detector and amplifier is important to consider when comparing
absolute measurements between chopped (optically modulated or ac) and dc measurements.
Chopped measurements are not part of the typical calibration and are not considered here.
Information on uncertainties with chopped radiation measurements can be found in Ref [39].


7.3      Transfer from Cryogenic Radiometer to Working Standards

In this section a detailed listing of the uncertainty components for each type of working standard
is   provided along with a description of how each component was obtained. The data was
calculated at 5 nm intervals as  shown in the figures; and abbreviated numerical tables are
provided.   The amplifier calibration uncertainties are all identical because identical amplifiers
are   used and they are calibrated using the same equipment and procedure.            Wavelength
calibration,        bandpass    effects,   ambient    temperature    effects,     ambient stability,
                                                                                long-term
reproducibility,       DVM      uncertainty, stray-light uncertainty components were calculated as
described      in    Sec. 7.2   using typical data.     All uncertainty components were considered
independent and combined by RSS to get the relative combined standard uncertainty shown.

7.3.1    Visible Silicon Working Standards (Vis WS) Uncertainty


Table 7.2 lists the uncertainty components for the two transfer calibrations used for the Vis WS.
The Vis Trap and Ge TS uncertainties are from the L-1 ACR transfer [23]. The bandpass effect
isnegligible (<0.01 %). The amphfier uncertainty components (0.04 %) for the WS and TS are
combined by RSS for a value of 0.06 % in the table. As mentioned in Sec. 7.2.3, the change in
ambient temperature is estimated to be a maximum of 1 °C. The long-term stability is estimated
by using the typical data for a Vis WS over a one year period. All the components are shown at
5 nm intervals in Figure 7.2a.     The components were combined by RSS to get the relative
combined standard uncertainty listed in Table 7.2 and shown at 5 nm intervals in Figure 7.2b.




                                                           59


          Table 7.2. Visible working standard uncertainty (transfer from Vis Trap and Ge TS)
                                          Uncertainty conlribution from each component of uncertainty [%]
                                              Trati
                                              1.
                                                     ^fpr
                                                1 ullol^^l   Vis WS &                                                   R pnrr\riiipih-    Relative
                            Vis WS-to-         Std-to-       Transfer Std       Monochro-     Vis     WS    Vis WS        ility and       combined
             Transfer Std    monitor          monitor         amplifier            mator     temperature    long-term       other          standard
Wavelength   calibration    ratio noise      ratio noise     calibration        wavelength   coefficient    stability   components        uncertainty
   [nm]        Type B        Type A           Type A           Type B            TypeB         Type B        Type B       Type A             |%]
   350          0.05           0.03                0.04         0.06               0.04         0.02          0.23          0.17             0.30
   375          0.05           0.01                0.01         0.06               0.04        0.01           0.19          0.10             0.23
   400          0.05           0.00                0.01         0.06               0.03        0.01           0.14          0.05             0.17
   425          0.05           0.00                0.01         0.06               0.02        0.01           0.10          0.03             0.13
   450          0.05           0.00                0.00         0.06               0.01         0.01          0.07          0.01             0.11
   475          0.05           0.00                0.00         0.06               0.01        0.00           0.05          0.01             0.09
   500          0.05           0.00                0.00         0.06               0.00        0.00           0.04          0.01             0.09
   525          0.05           0.00                0.00         0.06               0.00        0.00           0.03          0.01             0.08
   550          0.05           0.00                0.00         0.06               0.00        0.00           0.02          0.01             0.08
   575          0.05           0.00                0.00         0.06               0.00        0.00           0.02          0.01             0.08
   600          0.05           0.00                0.00         0.06               0.00        0.00           0.02          0.01             0.08
   625          0.05           0.00                0.00         0.06               0.00        0.00           0.02          0.01             0.08
   650          0.05           0.00                0.00         0.06               0.00        0.00           0.01          0.01             0.08
   675          0.05           0.00                0.00         0.06               0.00        0.00           0.01          0.01             0.08
   700          0.05           0.00                0.00         0.06               0.00        0.00           0.01          0.01             0.08
   725          0.05           0.00                0.00         0.06               0.00        0.00           0.00          0.01             0.08
   750          0.05           0.00                0.00         0.06               0.00        0.00           0.01          0.01             0.08
   775          0.05           0.00                0.00         0.06               0.00        0.00           0.01          0.01             0.08
   800          0.05           0.00                0.00         0.06               0.00        0.00           0.01          0.01             0.08
   825          0.05           0.00                0.00         0.06               0.00        0.00           0.01          0.01             0.08
   850          0.05           0.00                0.00         0.06               0.00        0.00           0.01          0.01             0.08
   875          0.05           0.00                0.00         0.06               0.00        0.00           0.02          0.01             0.08
   900          0.05           0.00                0.00         0.06               0.00        0.00           0.02          0.01             0.08
   925          0.05           0.00                0.00         0.06               0.00        0.01           0.02          0.01             0.08
   950          0.05           0.00                0.00         0.06               0.00        0.02           0.02          0.01             0.08
   975          0.10           0.00                0.00         0.06               0.04        0.07           0.40          0.04             0.43
  1000          0.10           0.00                0.00         0.06               0.07        0.19           0.52          0.09             0.57
  1025          0.10           0.00                0.00         0.06               0.13        0.42           0.50          0.21             0.71
  1050          0.10           0.00                0.00         0.06               0.21        0.76           0.29          0.37             0.93
  1075          0.10           0.00                0.00         0.06               0.20         1.0           0.10          0.49             1.1

  1100          0.10           0.00                0.00         0.06               0.22         1.2           0.02          0.58             1.3




                                                                           60


                                         Vis   WS (Haraaraatsu S1337-1010BQ) Uncertainty Components




                                   Vis   WS (Hamamatsu S1337-1010BQ) Relative Combined Uncertainty
    3.0   -|




          -
    2.5



  - 2.0   -




          -
    1.5




    0.0   -I       ,     ,     ;               ,      1       1      :         ,      ^     1         ,    ,     ,      ,




          350     400   450   500          550       600     650    700       750    800   850    900     950   1000   1050   1100

                                                                   Wavelength [nm]




               Figure 7.2. Visible WS uncertainty: (a) Vis WS uncertainty components at 5 nm
               intervals, (b) Vis WS relative combined standard uncertainty. The discontinuity
               in the curve at 950 nm is the result of calibrations with different standards.



7.3.2          Near-Infrared InGaAs Working Standards (IGA WS) Uncertainty

Table 7.3 hsts the pov^er responsivity transfer measurement uncertainty components using the
Vis WS and IGA TS.                 The amplifier uncertainty components (0.04 %) for the WS and TS are
combined by RSS for a value of 0.06% in the table from 700 nm to 1650 nm for the
measurements with the Vis WS and IGA TS. The amplifier uncertainty component is not
included for the relative measurements with the pyroelectric detector in 1999 from 1650 nm to
1800 nm. The long-term stability is the typical data for the IGA WS over one year. The
measurement uncertainty components are shown in 5 nm intervals in Figure 7.3a. The relative
combined standard uncertainty was determined by the RSS of all the components and is listed in
Table 7.3. Figure 7.3b shows the relative combined standard uncertainty at 5 nm intervals.




                                                                         61


            Table 7.3. Near-Infrared InGaAs working standard uncertainty (transfer from Vis WS,
            IGA TS, and pyroelectric detector)
                                                Uncertainty contribution from each component of uncertainty [%]
                                                    Transfer      IGA WS &                                                    Reproducib-    Relative
                                  IGA WS-to-         Std-to-      Transfer Std        Monochro-                   IGA WS       ility and    combined
               1   ranster Stcl    monitor          lllUllllUl     aiiipiiiiCi                                    long-term      other       standard
Wavelength     calibration        ratio noise      ratio noise    calibration         wavelength    error         stability   components    uncertainty
   [run]            Type B         Type A            Type A         TypeB              Type B      Type B          Type B       Type A         [%]
      700            0.08            0.00             0.00            0.06               0.04       0.01            0.20         0.02         0.23
      725            0.08            0.00             0.00            0.06               0.04       0.01            0.19         0.02         0.21
      750            0.08            0.00             0.00            0.06               0.05       0.01            0.19         0.02         0.19
      775            0.08            0.00             0.00           0.06                0.05       0.01            0.18         0.02         0.18
      800            0.08            0.00             0.00           0.06                0.05       0.01            0.18         0.02         0.17
      825            0.08            0.00             0.00            0.06               0.06       0.01            0.17         0.02         0.17
      850            0.08            0.00             0.00            0.06               0.10       0.02            0.17         0.02         0.18
      875            0.08            0.00             0.00           0.06                0.08       0.02            0.17         0.02         0.18
      900            0.08            0.00             0.00           0.06                0.08       0.02            0.16         0.02         0.19
      925            0.08            0.00             0.00            0.06               0.16       0.02            0.16         0.02         0.23
      950            0.08            0.00             0.00            0.06               0.07       0.02            0.15         0.02         0.17
      975            0.10            0.00             0.01           0.06                0.01       0.02            0.15         0.04         0.16
  1000               0.10            0.00             0.00            0.06               0.01       0.02            0.15         0.03         0.15
  1025               0.10            0.00             0.00           0.06                0.01       0.03            0.14         0.03         0.14
  1050               0.10            0.00             0.00           0.06                0.01       0.03            0.14         0.03         0.14
  1075               0.10            0.00             0.00           0.06                0.01       0.03            0.13         0.03         0.14
  1   100            0.10            0.00             0.00           0.06                0.01       0.03            0.13         0.03         0.14
  1   125            0.10            0.00             0.00           0.06                0.01       0.03            0.13         0.03         0.14
  1   150            0.10            0.00             0.00           0.06                0.01       0.03            0.13         0.03         0.14
  1   175            0.10            0.00             0.00           0.06                0.01       0.03            0.12         0.03         0.14
  1200               0.10            0.00             0.00           0.06                0.01       0.03            0.12         0.02         0.15
  1225               0.10            0.00             0.00           0.06                0.00       0.03            0.12         0.02         0.15
   1250              0.10            0.00             0.00           0.06                0.00       0.03            0.11         0.02         0.15
  1275               0.10            0.00             0.00           0.06                0.00       0.03            0.11         0.02         0.15
   1300              0.10            0.00             0.00           0.06                0.00       0.03            0.12         0.02         0.15
  1325               0.10            0.01             0.00           0.06                0.00       0.03            0.13         0.02         0.14
   1350              0.10            0.00             0.00           0.06                0.00       0.03            0.12         0.03         0.14
   1375              0.10            0.01             0.01           0.06                0.00       0.03            0.11         0.03         0.15
   1400              0.10            0.01             0.01           0.06                0.00       0.02            0.10         0.03         0.15
   1425              0.10            0.00             0.00           0.06                0.00       0.02            0.08         0.03         0.14
   1450              0.10            0.01             0.01           0.06                0.00       0.02            0.07         0.03         0.14
   1475              0.10            0.01             0.01           0.06                0.00       0.02            0.07         0.03         0.14
   1500              0.10            0.00             0.01           0.06                0.01       0.02            0.07         0.03         0.14
   1525              0.10            0.01             0.00           0.06                0.01       0.01            0.08         0.03         0.14
   1550              0.10            0.01             0.01           0.06                0.01       0.01            0.08         0.03         0.15
   1575              0.10            0.01             0.01           0.06                0.01       0.01            0.08         0.04         0.16
   1600              0.10            0.01             0.01           0.06                0.01       0.02            0.08         0.05         0.18
   1625              0.10            0.01             0.01            0.06               0.01       0.02            0.08         0.06         0.21
   1650              0.10            0.02             0.01            0.06               0.01       0.02            0.08         0,12         0.27
   1675              0.15            0.05             0.21                               0.22       0.02            0.08         0.49         0.66
   1700              0.15            0.09             0.23                               0.31       0.02            0.08         0.57         0.80
   1725              0.15            0.16             0.25                               0.36       0.02            0.08         0.74         1.0
   1750              0.15            0.22             0.27                               0.39       0.02            0.08         1.1          13
   1775              0.15            0.28             0.29                               0.41       0.02            0.08         1.4          1.7
   1800              0.15            0.35             0.31                               0.43       0.02            0.08         1.7          2.0




                                                                                 62


                                                      IGA WS (GPD GAP5000) Uncertainty Components




                                                                                                                               • Transfer Std calibration

                                                                                                                               "    IGA WS-to-moniior ratio noise

                                                                                                                               A Transfer Std-to-monilor ratio noise


                                                                                                                               y IGA    WS & Transfer Sid amplifier calibration

                                                                                                                                    M onochromaior wavelength
                                                                                                                                    Bandpass error

                                                                                                                               --   IGA WS long-term stability
      0.0
                                                                                                                               "    Reproducibility + other components
            700      800   900    1000         1100      1200    1300         1400        1500    1600   1700           1800

                                                            Wavelength [nm]

                                                                                                                                                                                  (a)



                                             IGA WS (GPD GAP5000) Relative Expanded Uncertainty (A = 2)
      4.5   -.




      4.0   •




            -
      3.5                                                                                                       .
                                                                                                                    .




  ^   3.0   -

  I 2.5     -




                                                                                                                                                                         1800

                                                                               Wavelength (ninj

                                                                                                                                                                                  (b)

                 Figure 7.3.      Near-Infrared                 IGA      WS uncertainty: (a) IGA WS uncertainty
                 components      at      5   nm       intervals,        (b) IGA WS relative    combined standard
                 uncertainty.



7.3.3            Ultraviolet Silicon Working Standards (UV WS) Uncertainty


The power responsivity transfer measurement uncertainty components for the UV WS which are
traceable to the L-1 ACR are hsted in Table 7.4. The amplifier uncertainty components (0.04 %)
for the WS and TS are combined by RSS for a value of 0.06 % in the table. The long-term
stability is the typical data for a UV WS over a one year period and is a significant component in
the uncertainty. As with the Vis WS and IGA WS, the measurement uncertainty components are
shown in 5 nm intervals in Figure 7.4a. The relative combined standard uncertainty listed in
Table 7.4 was determined by the RSS of each component. Figure 7.4b shows the relative
combined standard uncertainty at 5 nm intervals.




                                                                                     63


          Table 7.4.       UV working standard uncertainty (transfer from UV TS and Vis Trap)
                                           Uncertainty contribution from each component of uncertainty [%]
                                                               UV-100 WS
                              UV-100                                                                                                              Ivcpi uuuci u        ixclctll vt;

                              WS-to-            Std-to-            Std            Monochro-                           UVlOO WS                      ility and         combined
             Transfer Std     monitor          monitor          amplifier               mator   Bandpass                long-term                     other            standard
Wavelength   calibration     ratio noise      ratio noise      calibration        wavelength      error                  stability                components          uncertainty
   [nm]          TypeB        Type A           Type A            Type B             Type B      Type B                     TypeB                    Type A                [%l
   200            1.3           0.67             0.66             0.06                  0.00       0.14                     0.70                      0.27                1.7

   220            0.05          0.06             0.06             0.06                  0.10       0.11                     0.62                      0.27                0.70
   240            0.05          0.01             0.02             0.06                  0.08       0.08                     0.53                      0.33                0.64
   260            0.05          0.01             0.01             0.06                  0.04       0.06                     0.42                      0.29                0.52
   280            0.05          0.02             0.01             0.06                  0.02       0.06                     0.2!                      0.20                0.31
   300            0.05          0.01             0.01             0.06                  0.03       0.04                     0.13                      0.20                0.26
   320            0.05          0.01             0.01             0.06                  0.04       0.01                     0.21                      0.11                0.26
   340            0.05          0.01             0.01             0.06                  0.05       0.02                     0.26                      0.12                030
   360            0.05          0.01             0.01             0.06                  0.06       0.03                     0.27                      0.15                0J3
   380            0.05          0.01             0.01             0.06                  0.06       0.02                     0.25                      0.25                0J7
   400            0.05          0.01             0.01             0.06                  0.04       0.01                     0.21                      0.19                0.30
   420            0.05          0.00             0.01             0.06                  0.03       0.00                     0.15                      0.05                0.18
   440            0.05          0.01             0.00             0.06                  0.03       0.00                     0.08                      0.03                0.12
   460            0.05          0.01             0.01             0.06                  0.03       0.00                     0.05                      0.02                0.10
   480            0.05          0.01             0.00             0.06                  0.02       0.00                     0.06                      0.02                0.10
   500            0.05          0.01             0.01             0.06                  0,02       0.00                     0.06                      0.01                0.10




                                                        UV WS (UDT UVlOO) Uncertainty Components



                                                                                                    *     Transfer Std calibration


                                                                                                    «     UV-100 WS-to-monitor ratio noise

                                                                                                    *     Transfer Std -to -monitor ratio Doise


                                                                                                    X     UV-100 WS& Transfer Std amplifier calibration

                                                                                                    ^     M ODOchromator wavelength
                                                                                                          Bandpass error

                                                                                                    ^     UV-100 WS long-term stability

                                                                                                          Reproducibility + other components




                                                                                                                                                                (a)


                                                 UV Si WS (UDT UVlOO) Relative Combined Uncertainty




                                                                                  350

                                                                            Wavelength inm]

                                                                                                                                                                (b)

             Figure 7.4.         Ultraviolet       WS uncertainty: (a) UV WS uncertainty components at
             5   nm intervals, (b) UV WS relative combined standard uncertainty.



                                                                             64


7.4      Transfer from Working Standards to Customer Detectors

This    section   details   the   uncertainty    components    when    transferring    the   spectral   power
responsivity scale from the working standards to customer detectors.           The tables and figures are
calculated for specific photodiode models and would, in general, be different for other detectors.
These tables and figures serve as a starting point to estimate the minimum uncertainty value
possible from this measurement service using the current configuration.


The uncertainty in the spectral responsivity transferred to a customer's detector is determined
similarly to the working standards using Eq. (7.8).          Since, in general, it is not possible to know
the details of how a customer's detector is used; NIST policy [9, 57]          is   to not include estimates
of the uncertainties introduced by transporting the detector or its use by the customer.                These
additional uncertainties include long-term stability, differences in stray-light,            beam geometry,
and laboratory environmental conditions.

The stray-light is negligible and effects due to wavelength calibration uncertainty are minimized
when the working standard and test detector have the same response curve. In the case of a
germanium photodiode calibrated with the IGA WS, stray-light and bandpass are almost
completely negligible except near the ends of the responsivity spectral range where their
responsivities greatly differ.


The uncertainties were calculated         at    5 nm intervals as   shown in the figures.       Abbreviated
numerical uncertainty tables are provided.             The   amplifier calibration uncertainties are       all

identical because the amplifiers are identical units and are calibrated using the same equipment
and procedure.    Wavelength calibration, bandpass effects, ambient temperature effects,
long-term ambient stability, reproducibility,               DVM
                                                     uncertainty, stray-light  uncertainty
components were calculated as described in Sec. 7.2 using typical data.    All uncertainty
components were considered independent and were combined by RSS to get the relative
combined standard uncertainty shown.

The relative combined standard uncertainty as described in the previous section for the three
types of SCF WS is listed in Table 7.5 at 50 nm intervals and shown in Figure 7.5 at 5 nm
intervals. NIST policy is to report to customers the uncertainty using an expansion factor of
k^2. The example expanded uncertainties are listed in Table 2.2 at 50 nm intervals and shown
at 5   nm intervals in Figure 2.1.       The uncertainty components are described and shown for
example customer detectors in the following sections.




                                                       65


Table 7.5 Relative combined standard uncertainties for NIST spectral power
responsivity working standards for the UV, visible, and NIR spectral regions.

                                   Wavelength                Relative combined standard uncertainty [%]
                                          [nm]           UV (UV WS)          Visible (Vis WS)      NIR (IGA WS)
                                       200                    1.7
                                       250                    0.62
                                       300                    0.26
                                       350                    0.32                   0.30
                                       400                    0.30                   0.17
                                       450                    0.10                   0.11
                                       500                    0.10                   0.09
                                       550                                           0.08
                                       600                                           0.08
                                       650                                           0.08
                                       700                                           0.08              0.23
                                       750                                           0.08              0.19
                                       800                                           0.08              0.17
                                       850                                           0.08              0.18
                                       900                                           0.08              0 19
                                       950                                           0.08              0 17
                                      1000                                           0.57              0 15
                                      1050                                           0.93              0. 14

                                      1100                                           1.3               0.14
                                      1150                                                             0.14
                                      1200                                                             0.15
                                      1250                                                             0 15
                                      1300                                                             0.15
                                      1350                                                             0.14
                                      1400                                                             0.15
                                      1450                                                             0.14
                                      1500                                                             0.14
                                      1550                                                             0.15
                                      1600                                                             0.18
                                      1650                                                             0.27
                                      1700                                                             0.80
                                      1750                                                             1.3
                                      1800                                                             2.0




                                 UV SCF and Vis/NIR SCF WS Relative Combined Uncertainties
2.5



                                                                                                                      • UV WS
2.0
                                                                                                                      o VisWS
                                                                                                                      A IGA WS



1.5   -




            (a)   UV WS Relative Combined Uncertainty
1.0   -




                                (b) Vis   WS Relative Combined Uncertainty

0.5




0.0 4-

      200                 400                600             800              1000              1200           1400              1600   1800

                                                                      Wavelength |nm|



 Figure 7.5.                 Relative combined standard uncertainties for NIST spectral power
 responsivity working standards (a)                                UV WS, (b) Vis WS, and (c) IGA WS.



                                                                       66


    7.4.1    UV Silicon Customer Detector Example Uncertainty
    Table 7.6 lists the example uncertainty components for the calibration of a customer's UV
    silicon photodiode using the             UV
                                      WS. The UV WS calibration uncertainty is the relative
   combined standard uncertainty from Table 7.4. The amplifier uncertainty components (0.04 %)
   for the customer and WS are combined by RSS for a value of 0.06 % in the table. Uncertainty
   components for the temperature coefficient and long-term stability are not included in the
   uncertainty for transfer calibrations to customer photodiodes. The example relative combined
   standard uncertainty was determined by the RSS of the components.          The measurement
   uncertainty components are shown in 5 nm intervals in Figure 7.6a. Table 7.6 lists the relative
   expanded standard uncertainty {k = 2) and Figure 7.6b shows the relative expanded standard
   uncertainty {k = 2) at 5 nm intervals.


          Table   7.6.     Example uncertainty for customer OSI Optoelectronics UV-100                                       silicon
          photodiode

                               Uncertainty contribution from each component of uncertainty [%]

                                                         Customer &                                                  Relative          Relative
                           Customer-     UV WS-to-         UV WS            Monochro-               Reproducib-     combined       expanded
              UV WS        to-monitor      monitor        amplifier           mator      Bandpass   ility + other    standard     uncertainty
Wavelength   calibration   ratio noise    ratio noise    calibration        wavelength     error    components      uncertainty        (A = 2)

   [nm]       Type B        Type A         Type A          TypeB             Type B      Type B       Type A           [%|               |%I
   200         1,7            0.49           0.42           0.06               0.04        0.14         0.52           1.9              3.8

   220         0.70           0.16           0.05           0.06               0.03        0.11         0.46           0.86             1.7

   240         0.64           0.05           0.08           0.06               0.01        0.08         0.40           0.77             1.5

   260         0.52           0.05           0.08           0.06               0.02        0.06         0.34           0.64             1.3

   280         0.31           0.02           0.06           0.06               0.02        0.06         0.30           0.45             0.90

   300         0.26           0.08           0.01           0.06               0.01        0.04         0.29           0.40             0.80

   320         0.26           0.01           0.02           0.06               0.00        0.01         0.29           0.39             0.78

   340         0.30           0.08           0.03           0.06               0.01        0.02         0.28           0.42             0.84

   360         0.33           0.05           0.01           0.06               0.01        0.03         0.27           0.43             0.86

   380         0.37           0.03           0.09           0.06               0.01        0.02         0.25           0.46             0.92

   400         0.30           0.03           0.01           0.06               0.01        0.01         0.21           0J7              0.74

   420         0.18           0.05           0.04           0.06               0.01        0.00         0.18           0.27             0.54

   440         0.12           0.02           0.03           0.06               0.00        0.00         0.14           0.20             0.40

   460         0.10           0.02           0.03           0.06               0.00        0.00         0.11           0.16             0.32

   480         0.10           0.01           0.01           0.06               0.00        0.00         0.08           0.14             0.28

   500         0.10           0.02           0.00           0.06               0.00        0.00         0.05           0.13             0.26




                                                                       67


                            Example Customer UV Si Photodiode (OSI UV-100) Uncertainty Components




                                                             (a)



                     Example Customer UV Si Photodiode (OSI UV-100) Relative Expanded Uncertainty {k = 2)




 _      3.0   -




              200               250            300                 350            400               450     500

                                                           Wavelength [nm]



                                                             (b)

              Figure        Example customer UV Si photodiode uncertainty: (a) Example
                         7.6.
              uncertainty components at 5 nm intervals for transfer to a customer's OSI
              Optoelectronics UV-100 silicon photodiode, (b) Example relative expanded
              uncertainty (k = 2).


7.4.2         Visible Silicon Customer Detector Example Uncertainty


Table 7.7 lists the uncertainty components for the calibration of a customer's Hamamatsu S1337-
lOlOBQ or S2281                                             WS. The Vis WS calibration
                                visible silicon photodiode using the Vis
uncertainty         is     combined standard uncertainty from Table 7.1. The amplifier
                         the relative
uncertainty components (0.04 %) for the customer and WS are combined by RSS for a value of
0.06 % in the table.  The bandpass uncertainty component is negligible, but included for
comparison to the UV and NIR customer photodiode uncertainty tables.              Uncertainty
components for the temperature coefficient and long-term stability are not included in the
uncertainty for transfer calibrations to customer photodiodes. The example relative combined




                                                             68


    standard uncertainty was determined by the RSS of the components and is listed in Table 7.7.
    Figure 7.7a shows the measurement uncertainty components in 5 nm intervals. Figure 7.7b
    shows the relative expanded standard uncertainty {k = 2) at 5 nm intervals.

          Table 7.7.        Example uncertainty for customer Hamamatsu S 1337-1 01 OBQ or S2281
          silicon photodiode

                                 Uncertainty contribution from each component of uncertainty [%]

                                                          Customer &                                                     Rtlalivu      Relative
                             Customer-     Vis WS-to-       Vis WS            Monochro-               Reproducib-       combined      expanded
               V IS W o      to-monitor      monitor        amplifier            mator     Bandpass   ility ^   other    standard     uncertainty
Wavelength    calibration    ratio noise    ratio noise    calibration        wavelength     error    components        unccrtaintv     (A = 2)

   [nm]        TypeB          Type A         Type A         Type B             Type B      Type B       Type A             l%l           i%|
   350           0.30           0.03           0.04           0.06               0.00        0.02         0.17             0J6           0.72

   375           0.23           0.01           0.01           0.06               0.00        0.01         0.10             0.26          0.52

   400           0.17           0.00           0.01           0.06               0.00        0.01         0.05             0.19          0J8
   425           0.13           0.00           0.00           0.06               0.00        0.00         0.03             0.15          OJO
   450           0.11           0.00           0.00           0.06               0.00        0.00         0,01             0.12          0.24

   475           0.09           0.00           0.00           0.06               0.00        0.00         0.01             0.11          0.22

   500           0.09           0.00           0.00           0.06               0.00        0,00         0.01             0.11          0.22

   525           0.08           0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   550           0.08           0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   575           0.08           0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   600           0.08           0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   625           0.08           0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   650           0.08           0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   675            0.08          0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   700            0.08          0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   725            0.08          0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   750            0.08          0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   775            0.08          0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   800            0.08          0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   825            0.08          0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   850            0.08          0.00           0.00           0,06               0.00        0.00         0.01             0.10          0.20

   875            0.08          0.00           0.00           0.06               0.00        0.00         0,01             0.10          0.20

   900            0.08          0.00           0.00           0.06               0.00        0.00         0,01             0.10          0.20

   925            0.08          0.00           0.00           0.06               0.00        0.00         0.01             0.10          0.20

   950            0.08          0.00           0.00           0.06               0.00        0.00          0.01            0.10          0.20

   975            0.43          0.00           0.00           0.06               0.00        0.01          0.04            0.44          0.88

  1000            0.57          0.00           0.00           0.06               0.01        0.01          0.09            0.58          1.2


  1025            0.71          0.00           0.00           0.06               0.02        0.02          0.21            0.74          1.5


  1050            0.93          0.00           0.00           0.06               0.02        0.02          0.37            1.0           2.0

  1075            1.1           0.00           0.00           0.06               0.01        0.02          0,49            IJ            2.6

  1100            1.3           0.00           0.00           0.06               0.00        0.03          0.58            1.5           3.0




                                                                         69


                         Example Customer Visible Si Photodiode (Hamamatsu S2281/S1337-1010BQ) Uncertainty Components

      1.6


      1.4




      1.0-1
 I                                                                                                                        Vis   WS calibration
 1    0 8                                                                                                               w Customer-to-monitor ratio noise

 %    0.6   -
                                                                                                                        A Vis WS-to-monitor ratio noise

 i    0.4                                                                                                               X Customer & Vis WS amplifier calibration
 OS
                                                                                                                          Monochromator wavelength
      0.2 A
                                                                                                                        + Bandpass error
      0.0
                                                                                                                          Reproducibility and other components
            350    400   450   500    550   600   650   700   750    800         850   900   950   1000   1050   1100

                                                        Wavelength |nm]

                                                                                                                                                                    (a)



                                     Example Customer Visible Si Photodiode (Hamamatsu S2281/S1337-1010BQ)
                                                      Relative Expanded Uncertainty {k = 2)




                                                                           700         750

                                                                          Wavelength [nm]

                                                                                                                                                                    (b)

                  Figure 7.7.      Example customer Hamamatsu 1337-1 01 OBQ or S2281 Si
                  photodiode uncertainty: (a) Example uncertainty components at 5 nm intervals,
                  (b) Example relative expanded uncertainty {k = 2). The discontinuity in the curve
                  at 950 nm is the result of Vis WS calibration with different standards.



7.4.3             Near-Infrared Customer Detector Example Uncertainties

The calibration uncertainties for example customer indium gallium arsenide (InGaAs) and
germanium (Ge) photodiodes are presented in Table 7.8 and Table 7.9 respectively. Several of
the data columns are detector-dependent, thus these tables are presented as examples of typical
uncertainties for these types of photodiodes. The reported uncertainty does not include several
components - such as responsivity uniformity, polarization sensitivity, linearity, temperature
coefficient, and long-term stability - that are unknown for customer's photodetectors and
radiometers in general.


7.4.3.1 InGaAs Detector Example Uncertainty


Table 7.8 lists the uncertainty components for the calibration of a customer's InGaAs photodiode
using the            The IGA WS calibration uncertainty is the relative combined standard
                     IGA WS.
uncertainty from Table 7.3. The amplifier uncertainty components (0.04 %) for the customer




                                                                                 70


and WS are combined by RSS for a value of 0.06      %   in the table. The bandpass uncertainty
component is negligible, but included for comparison to the other customer uncertainty tables.
Uncertainty components for the temperature coefficient and long-term stability are not included
in the uncertainty for transfer calibrations to customer photodiodes.      The example relative
combined standard uncertainty was determined by the RSS of the components and is listed in
Table 7.8. The measurement uncertainty components are shown in 5 nm intervals in Figure 7.8a.
Figure 7.8b shows the relative expanded uncertainty {k = 2) at 5 nm intervals.

The example   relative  expanded uncertainty {k = 2) presented in Table 7.8 is for a GPD
Optoelectronics GPD5000 InGaAs photodiode.          Several of the uncertainty components are
detector-dependent in Table 7.8, thus this table is presented as an example representing typical
uncertainties for this type of photodiode.      The uncertainty is analyzed for each type of
customer-supplied InGaAs photodiode.




                                               71


          Table 7.8. Example uncertainty for customer InGaAs photodiode
                               Uncertainty contribution from each component of uncertainty [%]
                                                                                                                                   Relative
                           Customer-     IGA WS-to-       IGA WS            Monochro-               Reproducib-     combined      expanded
              IGA WS       to-monitor      monitor        amplifier            mator     Bandpass   ility + other    standard     uncertainty
Wavelength   calibration   ratio noise    ratio noise    calibration        wavelength     error    components      uncertainty     (A = 2)

   [nm]       Type B        Type A         Type A         TypeB              TypeB       TypeB        Type A           |%]           [%]
    700        0.23           0.02           0.02           0.06               0.01        0.00         0,08           0.25          0.50

    725        0.21           0.02           0.02           0.06               0.01        0.01         0.10           0.24          0.48

    750        0.19           0.02           0.02           0.06               0.01        0.01         0.12           0.24          0.48
    775        0.18           0.02           0.03           0.06               0.01        0.01         0.14           0.24          0.48

    800        0.17           0.02           0.03           0.06               0.00        0.01         0.16           0.24          0.48

    825        0.17           0.02           0.03           0.06               0.00        0.01         0.17           0.25          0.50
    850        0.18           0.02           0.03           0.06               0.01        0.01         0.19           0.28          0.56

    875        0.18           0.02           0.02           0.06               0.01        0.01         0.22           0.29          0.58

    900        0.19           0.01           0.02           0.06               0.01        0.01         0.24           0.31          0.62

    925        0.23           0.01           0.01           0.06               0.01        0.01         0.26           0.35          0.70

    950        0.17           0.01           0.01           0.06               0.01        0.01         0.28           0.33          0.66

    975        0.16           0.00           0.01           0.06               0.01        0.01         0.29           0.34          0.68

   1000        0.15           0.00           0.00           0.06               0.01        0.01         0.29           0.33          0.66

   1025        0.14           0.00           0.00           0.06               0.01        0.01         0.28           0.32          0.64

   1050        0.14           0.00           0.00           0.06               0.01        0.01         0.28           0.32          0.64
   1075        0.14           0.00           0.00           0.06               0.01        0.01         0.27           031           0.62

   1100        0.14           0.00           0.00           0.06               0.01        0.01         0.27           0.31          0.62

   1125        0.14           0.00           0.00           0.06               0.01        0.01         0.27           0.31          0.62

   1150        0.14           0.00           0.00           0.06               0.01        0.01         0.28           0.32          0.6

   1175        0.14           0.00           0.00           0.06               0.01        0.01         0.28           0J2           0.6

   1200        0.15           0.00           0.00           0.06               0.00        0.01         0.27           0.31          0.6

   1225        0.15           0.00           0.00           0.06               0.00        0.01         0.26           0.31          0.6

   1250        0.15           0.00           0.00           0.06               0.00        0.01         0.24           0.29          0.6

   1275        0.15           0.00           0.00           0.06               0.00        0.01         0.22           0.27          0.5

   1300        0.15           0.00           0.00           0.06               0.00        0.01         0.20           0.26          0.52

   1325        0.14           0.00           0.00           0.06               0.00        0.01         0.19           0.24          0.48

   1350        0.14           0.00           0.00           0.06               0.00        0.01         0.18           0.24          0.48

   1375        0.15           0.00           0.01           0.06               0.00        0.01         0.18           0.24          0.48

   1400        0.15           0.00           0.01           0.06               0.00        0.02         0.18           0.24          0.48
   1425        0.14           0.00           0.00           0.06               0.00        0.01         0.17           0.23          0.5

   1450        0.14           0.00           0.00           0.06               0.00        0.01         0.16           0.22          0.44

   1475        0.14           0.00           0.00           0.06               0.00        0,01         0.15           0.22          0.44
   1500        0.14           0.01           0.00           0.06               0.00        0.01         0.15           0.21          0.42

   1525        0.14           0.01           0.01           0.06               0.00        0.01         0.14           0.21          0.42

   1550        0.15           0.01           0.01           0.06               0.00        0.02         0.13           0.21          0.42
   1575        0.16           0.01           0.01           0.06               0.00        0.02         0.13           0.22          0.44
   1600        0.18           0.01           0.01           0.06               0.00        0.03         0.16           0.25          0.5

   1625        0.21           0.01           0.01           0.06               0.00        0.05         0.22           0.31          0.6

   1650        0.27           0.02           0.01           0.06               0.02        0.08         0.30           0.42          0.8

   1675        0.66           0.02           0.02           0.06               0.08        0.10         0.40           0.78          1.6

   1700        0.80           0.03           0.02           0.06               0.04        0.11         0,52           1.0           1.9

   1725        1.0            0.04           0.04           0.06               0.04        0.10         0.64           1.2           2.4

   1750        1.3            0.06           0.05           0.06               0.04        0.09         0.76           1.6           3.2
   1775        1.7            0.08           0.07           0.06               0.01        0.07         0.88           1.9           3.8
   1800        2.0            0.11           0.08           0.06               0.01        0.05         1.0            2.3           4.6




                                                                       72


                                          Example Customer InGaAs Photodiode Uncertainty Components




                                                                                                                      IGA WS calibraiion

                                                                                                                 »    Cusiomer-lo-monilor ratio noise

                                                                                                                 i,   IGA WS-to-monitor ratio noLse

                                                                                                                 X Customer & IGA WS amplifier calibration

                                                                                                                 -    Monochromalor wavelenglb

                                                                                                                      Bandpass error
     0.0
                                                                                                                      Reproducibility + other components
           700      800            1000      1100   1200        1300         1400   1500    1600   1700   1800

                                                           Wavelength |nml
                                                                                                                                                             (a)

                                 Example Customer InGaAs Photodiode Relative Expanded Uncertainty (A: = 2)




                                                                        1200         1300

                                                                        Wavelength |nm|
                                                                                                                                                             (b)

                 Figure   7.8.Example customer InGaAs photodiode uncertainty: (a) Example
                 uncertainty components at 5 nm intervals, (b) Example relative expanded
                 uncertainty {k = 2).


7.4.3.2 Ge Detector Example Uncertainty


Table 7.9 lists the uncertainty components for the calibration of a customer's thermoelectrically
cooled Ge photodiode using the IGA WS.   The IGA WS uncertainty is the relative combined
standard uncertainty from Table 7.3. The amplifier uncertainty components (0.04 %) for the
customer and WS are combined by RSS for a value of 0.06 % in the table. The bandpass
uncertainty component is negligible, but included for comparison to the other customer
uncertainty tables. Uncertainty components for the temperature coefficient and long-term
stability are not          included in the uncertainty for transfer calibrations to customer photodiodes.
The example relative combined standard uncertainty was determined by the RSS of the
components and is listed in Table 7.9.    Figure 7.9a shows the measurement uncertainty
components at 5 nm intervals. Figure 7.9b shows the relative expanded uncertainty {k = 2) at
5   nm intervals.

The example relative expanded uncertainty {k = 2) presented in Table 7.9 is for a Judson
EG&G J16TE2-8A6-R05M-SC Ge photodiode. As with the InGaAs transfer uncertaint>' in
Table 7.8 several of the uncertainty components are detector-dependent, thus this table is




                                                                               73


    presented as an example representing typical uncertainties for this type of photodiode.                                          The
    uncertainty is analyzed for each type of customer-supplied photodiode.


          Table 7.9. Example uncertainty for customer TE cooled Ge photodiode
                               Uncertainty contribution from each component of uncertainty [%]
                                                        Customer &                                                     Relative      Relative
                           Customer-     IGA WS-to-       IGA WS            Monochro-               Reproducib-       combined      expanded
              IGA WS       to-monitor      monitor        amplifier            mator     Bandpass   ility   + other    standard     uncertaintv
                                                                                                                                              '

Wavelength   calibration   ratio noise    ratio noise    calibration        wavelength     error    components        uncertainty     (k = 2)

   [nm]       TypeB         Type A         Type A         Type B             TypeB       Type B       Type A             1%]           [%1
   700         0.23           0.02           0.01           0.06               0.04        0.01         0.11             0.26          0.52
   725         0.21           0.02           0.01           0.06               0.02        0.01         0.10             0.24          0.48
   750         0.19           0.02           0.02           0.06               0.01        0.01         0.09             0.22          0.44
   775         0.18           0.02           0.02           0.06               0.01        0.01         0.08             0.21          0.42

   800         0.17           0.02           0.02           0.06               0.01        0.01         0.08             0.20          0.40
   825         0.17           0.02           0.02           0.06               0.03        0.01         0.07             0.20          0.40
   850         0.18           0.02           0.02           0.06               0.05        0.01         0.06             0.21          0.42
   875         0.18           0.02           0.02           0.06               0.05        0.01         0.06             0.21          0.42
   900         0.19           0.01           0.01           0.06               0.07        0.01         0.05             0.22          0.44

   925         0.23           0.01           0.01           0.06               0.08        0.01         0.05             0.26          0.52

   950         0.17           0.01           0.01           0.06               0.05        0.01         0.05             0.19          0.38

   975         0.16           0.00           0.00           0.06               0.02        0.01         0.05             0.18          0.36
  1000         0.15           0.00           0.00           0.06               0.01        0.01         0.06             0.17          0.34
  1025         0.14           0.00           0.00           0.06               0.01        0.01         0.06             0.17          0.34
  1050         0.14           0.00           0.00           0.06               0.01        0.01         0.07             0.17          0J4
  1075         0.14           0.00           0.00           0.06               0.02        0.01         0.07             0.17          034
  1100         0.14           0.00           0.00           0.06               0.01        0.01         0.07             0.17          0.34
  1125         0.14           0.00           0.00           0.06               0.01        0.01         0.07             0.17          034
  1150         0.14           0.00           0.00           0.06               0.00        0.01         0.06             0.17          0.34
  1175         0.14           0.00           0.00           0.06               0.00        0.01         0.06             0.17          0.34
  1200         0.15           0.00           0.00           0.06               0.01        0.01         0.05             0.17          0.34
  1225         0.15           0.00           0.00           0.06               0.01        0.01         0.05             0.17          03
  1250         0.15           0.00           0.00           0.06               0.01        0.01         0.04             0.17          0.34
  1275         0.15           0.00           0.00           0.06               0.00        0.01         0.04             0.16          0.32
  1300         0.15           0.00           0.00           0.06               0.00        0.01         0.04             0.16          032
  1325         0.14           0.00           0.00           0.06               0.00        0.01         0.03             0.16          032
  1350         0.14           0.00           0.00           0.06               0.01        0.01         0.03             0.16          032
  1375         0.15           0.00           0.00           0.06               0.01        0.02         0.03             0.16          032
  1400         0.15           0.00           0.00           0.06               0.01        0.02         0.03             0.16          032
  1425         0.14           0.00           0.00           0.06               0.01        0.02         0.03             0.16          032
  1450         0.14           0.00           0.00           0.06               0.01        0.02         0.03             0.16          032
  1475         0.14           0.00           0.00           0.06               0.01        0.02         0.03             0.16          032
  1500         0.14           0.00           0.00           0.06               0.02        0.02         0.04             0.16          032
  1525         0.14           0.00           0.00           0.06               0.06        0.02         0.05             0.17          0.34
  1550         0.15           0.01           0.01           0.06               0.08        0.02         0.05             0.19          038
  1575         0.16           0.01           0.01           0.06               0.07        0.02         0.06             0.20          0.40
  1600         0.18           0.01           0.01           0.06               0.06        0.03         0.08             0.21          0.42
  1625         0.21           0.01           0.01           0.06               0.06        0.03         0.09             0.24          0.5
  1650         0.27           0.01           0.01           0.06               0.09        0.03         0.11             0.32          0.6
  1675         0.66           0.02           0.02           0.06               0.19        0.03         0.14             0.70          1.4

  1700         0.80           0.02           0.02           0.06               0.24        0.03         0.17             0.86          1.7

  1725         1.0            0.03           0.04           0.06               0.25        0.03         0.19             1.1           2.2

  1750         1.3            0.05           0.06           0.06               0.19        0.03         0.22             1.4           2.8
  1775         1.7            0.07           0.08           0.06               0.14        0.03         0.25             1.7           3.4

  1800         2.0            0.10           0.10           OOf)               0.16        0.03         0.28             2.0           4.0




                                                                       74


                                  Example Customer TEC Ge Photodiode Uncertainty Components




                                                                                                                       * IGA WS calibration

                                                                                                                       « Customcr-to-raonitor ratio noise

                                                                                                                       ^ IGA WS-to-monitor ratio noise
                                                                                                                       X Customer & IGA WS amplifier calibration
                                                                                                                       '//   Monochromator wavelength

                                                                                                                       "- Bandpass error


                                                                                                                       O Reproducibility + other componails
700      800         900                      IJdII         HIKI        1411(1   151)1)   1600          1700    1800

                                                      Wavelength Inm)




                            Example Customer TEC Ge Photodiode Relative Expanded Uncertainty (Ar = 2)




                                                                                                                                                            O
                                                                                                                                                         C




700            800          900       1000            UOO          1200           1300           1400          1500             1600          1700              1800

                                                                   Wavelength jntn]




      Figure        Example customer TE cooled Ge photodiode uncertainty: (a)
                     7.9.
      Example uncertainty components at 5 nm intervals, (b) Example relative
      expanded uncertainty {k = 2).




                                                                            75


   7.4.4     Filtered Detector Example Uncertainty (Photometer)


   Special tests of filtered detectors (such as photometers) can be made under service ID number
   39080S. It should be noted that the relative uncertainty due to the reproducibility will increase
   due to the decrease in signal in the "wings" of the response. As mentioned in Sec. 7.2.1, when
   the slope of the responsivity curve is steep, the uncertainty due to wavelength calibration
   increases.   Also the uncertainty due to stray-light and bandwidth can increase by orders of
   magnitude relative to the uncertainties within the bandpass of the filtered detector.

   Table 7.10 lists the uncertainty components for the calibration of a customer's photometer using
   the Vis WS.  The Vis WS calibration uncertainty is the relative combined standard uncertainty
   from Table 7.2. The amplifier uncertainty components (0.04 %) for the customer and WS are
   combined by RSS for a value of 0.06 % in the table. The bandpass uncertainty component is not
   negligible for a detector with sharp changes in responsivity like a photometer.                                  Also, the     DVM
   and stray-light uncertainty components are significant for this measurement and are combined by
   RSS with the reproducibility. Uncertainty components for the temperature coefficient and
   long-term stability are not included in the uncertainty for transfer calibrations to customer
   detectors. The example relative expanded uncertainty (k = 2) was determined by the RSS of the
   components and is listed in Table 7.10. The measurement uncertainty components are shown in
   5 nm intervals in Figure 7.10a. Figure 7.10b shows the relative expanded uncertainty (k = 2) at
   5   nm intervals.

   Because several of the uncertainty components are photometer dependent, Table 7.10                                                 is

   presented as an example illustrating typical uncertainties for a customer's photometer.                                         The
   uncertainty is analyzed for each type of customer-supplied photometer.


          Table 7.10. Example uncertainty for customer photometer

                               Uncertainty contribution from each component of uncertainty [%]

                                                                                                    Reproducib-
                                                        Customer &                                  ility,   DVM,    Relative      Relative
                           Customer-     Vis WS-to-       Vis WS            Monochro-               stray-light,    combined      expanded
              Vis   WS     to-monitor      monitor        amplifier            mator     Bandpass    and other       standard     uncertainty
Wavelength   calibration   ratio noise    ratio noise    calibration        wavelength     error    components      uncertainty     (k = 2)

   [nm]       Type B        Type A         Type A         Type B             Type B      TypeB        Type A           |%]           [%l
   400          0.18          0.26           0.01           0.06               1.6         0.31          4.3           4.6           9.2

   425          0.14          0.02           0.01           0.06               0.39        0.17          0.68          0.82          1.6

   450          0.11          0.01           0.00           0.06               0.45        0.15          0.14          0.51          1.0

   475          0.10          0.00           0.00           0.06               0.48        0.13          0.06          0.51          1.0

   500          0.09          0.00           0.00           0.06               0.40        0.09          0.09          0.44          0.88

   525          0.09          0.00           0.00           0.06               0.18        0.07          0.07          0.23          0.46

   550          0.08          0.00           0.00           0.06               0.03        0.04          0.06          0.13          0.26

   575          0.08          0.00           0.00           0.06               0.11        0.02          0.06          0.16          0.32

   600          0.08          0.00           0.00           0.06               0.22        0.02          0.08          0.26          0.52

   625          0.08          0.00           0.00           0.06               0.35        0.06          0.13          0.39          0.78

   650          0.08          0.00           0.00           0.06               0.48        0.15          0.21          0.55          1.1

   675          0.08          0.00           0.00           0.06               0.60        0.30          0.35          0.76          1.5

   700          0.08          0.02           0.00           0.06               0.70        0.46          0.60          1.0           2.0

   725          0.08          0.21           0.00           0.06               0.74        0.51          4.5           4.6           9.2




                                                                       76


                                         Example Customer Photometer Uncertainty Components



                                                                                                                • Vis WS calibration


                                                                                                                « Customcr-lo-monilor ralio noise


   0.1
                                                                                                                i Vis WS-to-monilor ralio noise



  0.01                                                                                                          s!    Customer & Vis WS amplifier calibration


                                                                                                                X     M onochromator wavelength
 0.001

                                                                                                                '-•
                                                                                                                      Bandpass error

0.000]
                                                                                                                *     Reproducibility   & DVM & stray-light & other
         400   425   450         475   500   525      550    575      600     625      650   675   700   725
                                                                                                                      components
                                                   Wavelength |nni|




                                  Example Customer Photometer Relative Expanded Uncertainty (A: = 2)




                           450         475                   525            550        575                625             650                                   725

                                                                        Wavelength |niii|




         Figure 7.10. Example customer photometer uncertainty: (a) Example uncertainty
         components at 5 nm intervals, (b) Example relative expanded uncertainty (k = 2).




                                                                                  77


7.5      Spatial Uniformity Measurement Uncertainty

The uncertainty components for the responsivity spatial uniformity measurement of a typical Si
photodiode are listed in Table 7.11. Measurement repeatability, i.e., short-term drift, is the
relative standard deviation of three measurements in the center of the active area of the detector
during the spatial scanning measurements.     The measurement noise is the average standard
deviation of the mean of the three measurements. The relative combined standard uncertainty is
the RSS of the measurement repeatability, noise, and the one-day DVM uncertainty
specification.


The measurement repeatability uncertainty depends on the SNR of the detector and noise due to
the amplifier and DVM. The measurement noise varies spectrally, primarily due to the change in
monochromator flux magnitude with wavelength. Note that the variation in responsivity over
the measured area is typically much larger than this uncertainty value.


The reported uncertainty is not an indication of the uniformity measurement reproducibility. It
does not consider other components which contribute to the reproducibility uncertainty, such as,
the ability to reproduce the same irradiance geometry and detector alignment.        Uniformity
reproducibility results have been reported [56] for a Hamamatsu S1337-1010BQ with a standard
deviation of 0.033 % at 500 nm and 0.25 % at 1000 nm.


The intended primary use of the reported uniformity results                           is    qualitative.   The reported
uniformity indicates if any large discontinuities are present in the responsivity uniformity that
can lead    to   larger than expected uncertainties in responsivity measurements.                           Quantitative
application of the reported uniformity results requires examination of the irradiance geometry
and equipment involved.

      Table 7.11. Photodetector spatial uniformity measurement repeatability uncertainty
                                    Uncertainty contribution from each component of
                                                    uncertainty [%]
                                                                                            Relative
                                                                                           combined
                                                     Measurement                            standard
                       Wavelength   Repeatability       noise            DVM               uncertainty
                          [nm]         TypeB           Type A           Type A                [%]

                          500          0.0020           0.0012           0.0007              0.0025

                          1000         0.0056           0.0033           0.0007              0.0065




                                                         78


    8.       Quality System

    The spectroradiometric detector measurements described in this publication are part of the NIST
    Optical Technology Division calibration services and are in compliance with the NiST Quality
    System for Measurement Services [8, 80] based on the ISO/IEC 17025:2005 [1, 81]. Although
    quality procedures have always been in place, they varied from calibration service to calibration
    service within the Division.   The quality control procedures were typically limited to the
    technical aspects of the measurements, such as the yearly calibration of voltmeters, the use of
    multiple working standards, and their routine rotation.


    In 1993 the Optical Technology Division began developing a calibration quality system based on
    ANSI/NCSL Z540-1-1994 (the predecessor of ISO/IEC 17025) [82-84]. The outcome was to
    unify   all                                 by the Division with standard formats and similar
                  the calibration services offered
    procedures. Balancing fiinctionality and bureaucracy was a concern from the start. Efforts were
    directed toward developing a usefiil and practical quality system. Excessively sophisticated and
    complex procedures are avoided, along with redundant documentation. Tools such as checklists,
    forms, and flowcharts are used where applicable.


    8.1      Control Charts

    Control charts are a standard statistical tool used for tracking a process over time [85].        For
    calibrations, the working standards are randomly chosen each week allowing all of the working
    standards to be compared to each other over time.  The responsivity of a given working standard
    detector can then be tracked over time using control charts.In practice, only a few wavelengths
    (e.g., every 100 nm) need to be plotted on a control chart for each working standard.       An
    example control chart for a visible working standard at 600 nm is shown in Fig. 8.1. The center
    line is the mean responsivity during a period when the measurement process is stable (i.e., "in
    control"). The upper control limit (UCL) and lower control limit (LCL) are respectively plus
    and minus three times the standard deviation of the responsivity reproducibility measurements.
    This should include almost all of the expected random measurement fluctuations. Figure 8.1
    shows a trend in the responsivity measurements that does not appear to be due to random
    fluctuations but is still within the control limits. This demonstrates the value of control charts.




I

                                                     79


                        0.31310
                                                         1   I    I   I     I
                                                                                I
                                                                                     1   I   1     I

                                                                                                       I
                                                                                                           I   I   I    I

                                                                                                                            I
                                                                                                                                I   I    I    I
                                                                                                                                                   z




                P       0.31305                                                                                                                   ~ UCL
                 s
                o
                g       0.31300


                                                                                m                                                                  -   Center
                        0.31295
                                                                                                                                                   ;   Line
                o                                        •
                n.      0.31290                                                                                                                   _I



                        0.31285                                                                                                                   ^ LCL

                        0.31280     _l      I   I    U   I   I
                                                                  I   I     I   I    I   I   I     I   I   1   I   I    I   I   I   I    I    I    I

                            21 -Sep- 1992           1-De(:-1992           19-Apr-1993            14-Sep-1995           6-Aug-1996            3-Oct-1996

                                                                                    Time [days]


       Figure    8.1.       Control chart example for a                                                NIST        Visible              Working Standard
       (Vis WS).



8.2    Interlaboratory Comparisons

NIST has historically been involved with many interlaboratory comparisons of spectral power
responsivity. In 1993 NIST participated in an international intercomparison carried out by the
Bureau International des Poids et Measures (BIPM) over the 250 nm to 1000 nm wavelength
region [36, 86]. There have also several bilateral intercomparisons, such as a NIR bilateral
intercomparison between NRC (Canada) and NIST in 2001 [87].

The International Committee of Weights and Measures (Comite' International des Poids et
Mesures, CIPM), under the authority given to it in the Metre Convention, crafted a Mutual
Recognition Arrangement (MRA). In 1999, the CIPM MRA was signed by the directors of the
national metrology institutes (NMIs) of thirty-eight Member States of the Metre Convention
(including NIST, the U.S. NMI) and representatives of two international organizations. Sixty-
seven other institutes have now signed the MRA^. The MRA objectives are to establish the
degree of equivalence of national measurements standards maintained by NMIs; to provide for
the mutual recognition of calibration and measurement certificates issued by NMIs; and to
thereby provide governments and other parties with a secure technical foundation for wider
agreements related to international trade, commerce and regulatory affairs.

Under the MRA, the metrological equivalence of national measurement standards are to be
determined by a set of key comparisons chosen and organized by the Consultative Committees
of the CIPM working closely with Regional Metrology Organizations (RMOs).

At the annual meeting in 1997 of the Consultative Committee for Photometry and Radiometry
(CCPR), several Key Comparisons were identified in the field of optical radiation metrology,
one of which, K2, was spectral (power) responsivity.     The Key Comparison of Spectral
Responsivity was divided into three separate comparisons covering different spectral regions:




 More information about the MRA can be found at the BIPM website http://vvwvv.bipm.org/en/cipm-Tnra.^




                                                                                    80


K2.a (900 nm to 1600 nm), K2.b (300 nm to 1000 nm), and K2.c (200 nm to 400 nm).                                    1 hcse
intercomparisons and NIST's participation are described in the following sections.


8.2.1      CCPR K2.a (NIR) 900 nm to 1650 nm
The Key Comparison K2.a which covered the spectral range from 900 nm to 1600nm was
piloted by NIST.  InGaAs photodiodes were used as the intercomparison artifacts. All of the
measurements are complete, but the final results have not been published [88] at the time of this
document's publication.

8.2.2      CCPR K2.b (Visible) 400 nm to 950 nm
The Key Comparison CCPR-K2.b (300 nm to 1000 nm) was piloted by the BIPM. A total of 17
NMIs participated in this comparison. Four silicon detectors (single element and trap type) were
measured by each participant and by the pilot laboratory (BIPM).                         Figure 8.2 summarizes the
results.


The following graph is given to provide more information on the transfer detectors (they are not
graphs of equivalence): they show the relative differences from the KCRV (base line) when
either traps or single diodes are used as transfer detectors. The uncertainty bars (coverage factor
k^l) correspond to NIST's uncertainty combined with the uncertainty of the transfer. They do
not include the uncertainty of the reference.




   o

    £




   Is
   •a




           250   300   350   400   450   500   550   600    650   700        750   800   850   900   950   1000   1050
                                                     Wavefength / nm


                                                      NIST

           Figure 8.2.  NIST difference from KCRV                       in    CCPR K2.b (Visible) Key
           Comparison (NIST measured in Dec. 2000.).




                                                           81


8.2.3   CCPR K2.C (UV) 200 nm to 450 nm
The third spectral responsivity Key Comparison (K2.c) started in December 2003 and covers the
spectral region of 200 nm to 400 nm. This comparison is still in progress and no results are
available at the time of the publication [88] of this document.


8.3     Changes in the Spectral Power Responsivity Scale

8.3.1   UV Scale (200 nm to 500 nm)
The most recent realization of NIST's spectral radiant power responsivity scale in the 200 nm to
500 nm spectral region (UV SCF) was 2005. The changes in the UV WS assigned values from
the previous realization in 2001 are shown in Figure 8.3.     The difference between the two
                                                                                  UV WS.
realizations includes changes in both the realized scale and in the responsivities of the
Some of the changes seen are larger than the 2005 expanded uncertainty {k = 2). Because of
these changes, new UV photodiodes were investigated to replace the current UV WS. The
photodiodes chosen as new UV WS are the International Radiation Devices (IRD) model UVG-
100 photodiodes^^. These diodes have a 10        x 10       mm            mm
                                                          active area. The characterization and
calibration of a group of four UVG-100 diodes is continuing at this time. It is expected that they
will replace the current UV WS in 2008.




                       UV WS Change from 2001 Scale.




          200             250                  300                  350                 400                450        500

                                                             Wavelength |nm]

                      -^UVWS Change 2001 to 2005       ^.   UV WS Exp Uncert 2005 (+)     UV WS Exp Uncert 2005 (-)


        Figure 8.3. Change in the UV spectral power responsivity scale (UV WS) from
        2001 to 2005 and expanded uncertainty {k = 2).




  International Radiation Detectors (IRD), Torrance,        CA ( htip://www.ird-inc.com/      l.




                                                               82


8.3.2   Visible Scale (350 nm to 1100 nm)


The current responsivity scale from 350 nm to 100 nm for spectral radiant power at the NIST
                                                                  1


Vis/NIR SCF was realized in 2006. The changes in the Vis WS assigned values from the
previous reahzation in 2005 are shown in Figure 8.4. The uncertainties were significantly
reduced beyond 950 nm because of the Ge TS calibrated by SIRCUS. The uncertainty still
increases beyond 950 nm mainly due the temperature coefficient of the photodiodes. (See the
Vis WS uncertainty Sec. 7.2.1.) New temperature controlled mounts were acquired to keep the
Vis WS at a constant temperature which will reduce this uncertainty. The uncertainty beyond
950 nm will sdll be larger than in the visible region due to the increasing spadal non-uniformity
of the diodes as the wavelength approaches the Si bandgap.




                                                                  700                              900          1000              1100

                                                           Wavelength (nm]

            -Vis WS Change   WSExp Uncert 2005 (+) _s>-- WSExp Uncert 2005 {-) -^-WSExp Uncert 2006 (+)   WSExp Uncerl 2006 (-)


        Figure 8.4. Change in the visible spectral power responsivity scale (Vis WS)
        from 2005 to 2006 and expanded uncertainties {k = 2).




                                                                83


8.3.3     NIR Scale (700 nm to 1800 nm)

The NIR spectral radiant power responsivity scale (IGA WS: 700 nm to 1800 nm) at the Vis/NIR
SCF was last realized in 2006, except in the 1650 nm to 1800 nm region where scale is still
based on the 1999 realization [49]. The previous NIR WS were a group of four Ge WS
described in the 1998 edition of this document [46]. The Ge WS and IGA WS were calibrated
concurrently in 1999 as described in Sec. 5.4.3. The change of the assigned values of the
IGA WS from the previous realization in 1999 (700 nm to 1650 nm) is shown in Figure 8.5. The
change of the assigned values to the Ge WS from the realization in 1 996 to 1 999 is shown in
Figure 8.6.




    .2.0 -L.      --                    -
        700          800          900           1000          1100             1200          1300             1400           1500          1600           1700

                                                                      Wavelength [nm|

        -»- IGA WS Change     IGA WS Exp Uncert 1999 (+)     IGA WS Exp Uncert 1999 (-) --^!>IGA WS Exp Uncert 2006 (+) -*-IGA WS Exp Uncert 2006 (-)



          Figure 8.5. Change in the NIR spectral power responsivity scale (IGA WS) from
          1999 to 2006 and expanded uncertainties {k = 2).




          700          800       900          1000         1100         1200          1300             MOO           1500           1600      1700         1800

                                                                        Wavelength |nin|

    -^GeWS Change 1996 to 1999 -s-WSExp Uncertainly 1996 (+) -»- WS Exp Uncertainty 1996     (-)   -*~WSExp Uncertainty 1999 (+) ~-*~WS Exp Uncertainty 1999 (-)


          Figure 8.6. Change in the NIR spectral power responsivity scale (Ge WS) from
          1996 to 1999 and expanded uncertainties {k = 2). The current IGA WS were
          calibrated concurrently with the Ge WS in 1999.




                                                                           84


9.        Characteristics of Photodiodes Available from NIST

This section describes the characteristics of the siHcon photodiodes provided by                    NIST under
Service ID numbers 3907 IC, 39073C, and 39077C.         The physical and electrical characteristics
of the photodiodes are discussed and the results of linearity measurements are given.


9.1       Hamamatsu S1337-1010BQ
Hamamatsu SI 337-10 lOBQ silicon photodiodes have been supplied by NIST as spectral radiant
power responsivity standards. NIST currently supplies a similar diode, the Hamamatsu S2281
for this purpose under NIST Service ID numbers 39073C and 39077C. The major differences
between the SI 337-1 OlOBQ and the S2281 photodiodes are how they are packaged and the
shape of the active area. The S1337-1010BQ is packaged in a square ceramic package with a
square active area. The S2281 is packaged in a round package with a round active area. As
mentioned previously, the Hamamatsu SI 337 series diode is a popular diode for radiometric
                                                                  Hamamatsu describes" the
standards and it has been extensively characterized [35, 36, 89, 90].
S1337-1010BQ as a p-n diode with a 1 cm x 1 cm active area, a fused quartz window, and a
ceramic case. The spectral response range is < 190nm to IlOOnm with a peak at 960 nm.
Changes in spectral responsivity have been noted with the Hamamatsu SI 337 and S2281 models
when exposed to light < 250 nm [64, 91, 92]. The S1337-1010BQ also has a high shunt
resistance (dynamic impedance), with a typical value of 200                   MQ and a minimum value of
50 MQ".

The typical measured spectral responsivity and quantum efficiency are shown in Figure 6.2 and
Figure 6.3, respectively. The typical spatial uniformities measured at 500 nm and 1000 nm are
shown in Figure 6.4a and b, respectively. Because the responsivity of a photodiode can be
affected by temperature, the temperature coefficient of several SI 337 series photodiodes were
measured using a temperature-controlled fixture. All of the measurements were made following
the typical spectral responsivity procedures at temperatures around 25 °C. Figure 9.1 shows the
average temperature coefficient of the Hamamatsu SI 337 series photodiode. A second common
silicon photodiode series, the SI 226, is shown for comparison in Figure 9.1 along with the
wavelength of peak responsivity for each photodiode.

The linearity of the S1337-1010BQ at 633 nm is shown in Figure 9.2 spanning irradiance level
from 0.5 mW/cm'' to 6.6 mW/cm''. Each data point represents the ratio of the photodiode
responsivity at the indicated irradiance to the responsivity at low power. The linearity was
measured by using a beamsplitter to irradiate two photodiodes at approximately a 10:1 intensity
ratio, with the diode aperture filled and uniformly irradiated [79]. The linearity is dependent on

the irradiation geometry and will differ for spot sizes significantly smaller than the aperture size.




     These values are from the manufacturer's catalog, Photodiodes, Cat. No.       KPD 0001 E05. Aug.    1996 T.
Hamamatsu Photonics K. K., Sohd State Division,   1   126-1, Ichino-cho, Hamamatsu City, 435-91, Japan




                                                         85


                                                                                                                                                                                                                                                                    r




        0.014                                          I   I   I   I           I       I        I       I            I   I    I       I               I       I       I   I            I       I       I       I               I   I   I       I                I   I   I   I
                                                                        I                                        I                            I                                   I                                    I                               I




        0.012


        0.010    P-



AS      0.006    -
SAT                                                                                                                                                                       S1337 Si (25 ° C)
        0.004    t-
                                                                                                                                      Si;126 Si (25
                                                                                                                                                                              °
                                                                                                                                                                                  C)                               \                                       88

        0.002

                              M 2 £
                                          S"                                -s-»-®-iB-»-«w-a e-s




       -0.002         I   I     I     I        I       I   I                           I        I       I
                                                                                                            1    I   I   I    I       I
                                                                                                                                              1
                                                                                                                                              I       I       I       I   I       I    I       I       I       I       I       I   I   I       I       I        I   I   I   I




                300                       400                          500                                  600                           700                                 800                                  900                             1000                         1100

                                                                                                                     Wavelength [nm]

      Figure 9.1.             Temperature coefficient of silicon Hamamatsu S1226 and S1337
      photodiodes.



        1.005                                                                              -1
                                                                                                - - - - - - - - - - - - - - - -r- - - - -
                                                                                                    I        I       I    I       I       I       I       1       I       I       I        I       I       I       I               I       I       I       I




        1.000

'to
s
o
a
v>
        0.995




>       0.990

-
        0.985    -



        0.980    L-i-i                                                             I
                                                                                                                              _i          I       I       I       I       I       I        I       r       I       I       I       I       I       I       L.



                0                                  1                               2                                     3                                        4                                        5


                                                                                                        Irradiance [mW/cm^]


      Figure 9.2. Linearity of Hamamatsu S1337-1010BQ at 633 nm.




                                                                                                                         86


9.2       Hamamatsu S2281
Hamamatsu S2281 silicon photodiodes are currently provided by NIST as standards of spectral
responsivity  (NIST Service ID numbers 39073C and 39077C).               The characteristics are
essentially identical to the S1337-1010BQ.       Since the spectral responsivity and quantum
efficiency of the S2281 is almost indistinguishable from the SI 337, they are not shown in Figure
6.2 and Figure 6.3. The significant differences between the two diode models are that the S2281
has a 1 cm"" active area that is circular instead of square and it is housed in a metal case with a
BNC connector. The BNC case simplifies the photodiode mounting since no electrical wiring is
required.


9.3       OSI Optoelectronic UV-100

UDT Sensors UVlOO silicon photodiodes have been supplied by NIST as spectral radiant power
responsivity standards. UDT Sensors was acquired by OSI Optoelectronics in 1990 and stopped
using the name "UDT Sensors, Inc." around 2004.                          The OSI Optoelectronics UV-100 silicon
photodiodes are currently provided as spectral responsivity standards in the                  UV (NIST Service
ID number 3907 IC).                 OSI Optoelectronic          literature     describes the       UV-100 as having an
inversion layer structure, excellent          UV responsivity, and high shunt resistance. The UV-100 has
a quartz      window, a       1    cm^ circular active area, and is housed in a metal case with a BNC
connector similar to the Hamamatsu S2281.                       The spectral response range is from < 200 nm to
1   100 nm with a peak around 760 nm. The typical shunt resistance value is 10 MQ'-.

The    linearity   of the UV-100, shown in Fig. 9.3 442 nm, spans irradiance levels from
                                                                        at

0.1 mW/cm" to 1.1 mW/cm" with and without a reverse bias voltage. Each data point represents
the ratio of the photodiode responsivity at the indicated irradiance to the responsivity within the
linear region.     The linearity was measured by using a beamsplitter to irradiate two photodiodes at
approximately a 10:1 intensity ratio, with the diode aperture filled and uniformly irradiated [79].
The linearity is dependent on the irradiation geometry and will differ for spot sizes significantly
smaller than the aperture size.


The change in the responsivity as a function of bias voltage for this type of photodiode at 442 nm
is shown in Figure 9.4. For wavelengths shorter than 450 nm, a 1 V bias can be used to improve

the linearity of the photodiode without significantly changing the spectral responsivity.                          There
will however be some dark current and 1// noise introduced which will limit the minimum usable
signal.




      These   values   were       taken   from   the   OSI   Optoelectronics   2007   Optoelectronic   Components Catalog
( htlp://vvww.udL.com/OSI-Optoelectronics-Cata]o!£-2007.pdf),           OSI     Optoelectronics.    12525   Chadron Ave..
Hawthorne, CA 90250, USA.




                                                                 87


            1.1              1-       1        1           1       .   1               1        1        1                                    1     1       1
                                                                                                                                                                           1   1   1




            1.0      -            ®            »   -               •   »
                                                                                            ®
                                                                                                                  1       -             1
                                                                                                                                                                               -        -


S
                     -
                                                       No Bias Volta ge                                      e
o           0.9
                                                                                                                      •
a.                                                                                                                                  1       VBias
                                                                                                                          •
                     -                                                                                                                                                                   -
<u
>           0.8


9J                                                                                                                                                      •
            0.7



                                                                                                                                                                           1   1   1

            0.6              1        1        1




                   0.0                             0.2                         0.4                               0.6                0.8                         1.0                      1.2




                                                                                      Irradiance [mW/cm ]


          Figure 9.3. Linearity of UDT Sensors UVlOO at 442 nm.




             1.2



             1.0                      -*--»-*«»«4                                                   ^        IS                                    ^                   i
                                                                                                                                                                           -       --


     '>
                             •            V                    :
                                                                           «
     S      0.8          •
     o                                    ImW/cm^              :




                                                                               >^
                                                       ^
     ^      0.6
                                           :
                                                               :




     >
             0.4         -                 1                   :




             0.2




                   0.0                    0.5                  1.0                   1.5                     2.0              2.5                 3.0                 3.5               4.0


                                                                                           Bias Voltage [V]


          Figure 9.4. Responsivity dependence on bias voltage of UDT Sensors UVlOO at
          442 nm.




                                                                                                    88


9.4     Detector Mounting Fixture Mechanical Drawings

        Note:       As stated in the Introduction, this document follows the NIST policy of
         using the International System of Units (SI).
                                                    The following mechanical drawings
        were originally prepared in English units and are presented without converting
        the values shown to SI units.


The detector mounting fixtures for the Hamamatsu S2281 and the OSI Optoelectronics UV-100
silicon photodiodes are designed for convenient handhng and use.       The fixture housings are
black anodized aluminum and the 5.08 cm diameter was chosen as a convenient size for use with
common optical mounts. Most of the fixtures also have a threaded hole (1/4-20: a common
English thread size and not shown in drawings) on the side of the fixture for a standard optical
table post. Each fixture has an engraved serial number on the back. Black anodized aluminum
covers (not shown) were added later to protect the photodiodes during storage and shipment.


The OSI Optoelectronics UV-100 and Hamamatsu S2281 photodiodes are housed in metal cases
with BNC outputs. This simplifies the mounting fixture and reduces the construction time since
no electrical wiring is required. The mounting fixture mechanical diagram for the UV-100 and
S2281 diodes is shown in Figure 9.5.

           Material: Aluminum
           Finish: Black Anodized

                                           4-40 tapped
                                           through
                                  0.25'
                      1_


            0.125




           1"      0.625"                  1"        2"




            0.200'^




      4 X 2-56
      tapped                0.375" 0.25'
      blind hole


         Figure        Mechanical diagram
                       9.5.                               of OSI   Optoelectronics   UV-100 and
         Hamamatsu S2281 mounting fixture.

The detectors NIST issues to customers are supplied in a wooden box with a form-fitting foam
insert to hold the photodiode fixture. An anodized aluminum cap is pro\ ided to protect the
detector when not in use. Figure 9.6 is a photograph of the NIST issued photodiode, fixture, cap,
and wooden storage box.




                                                          89


Figure 9.6. Photograph of a sample NIST issued photodiode in mounting fixture,
cap, and wooden storage box.




                                     90


10.      Future Work

This section will discuss the future modifications and improvements to the UV and Vis/NIR
SCFs. Several publications are planned to describe these modifications and improvements to the
SCFs.     This publication describing the measurement services offered by the UV and Vis/NIR
SCFs will be revised every 3 to 5 years.

In the near future, single element nitrided Si detectors will be used as working standards in the
UV.     Nitrided sihcon photodiodes have been reported with higher responsivities, better spatial
uniformity, and a lower sensitivity to UV-induced changes than other Si photodiodes [89-91, 93,
94].     To reduce   the    uncertainty   component due   to        laboratory   temperature   fluctuations,
temperature-controlled mounts will be used with the Vis    WS. New windowless InGaAs
photodiodes will be used as transfer standards from the SIRCUS facility to the SCF. These
photodiodes are mounted in temperature-controlled housings.

Several major modifications will be made to the UV SCF.            A new, higher efficiency UV
monochromator (with automated order sorting filters) and larger linear translation stages have
been purchased and will be integrated into the UV SCF when the measurement schedule allows.
The translation stages will replace the rotating stage and small linear stages that have limited the
UV SCF to measuring only one test detector at a time. The new stages will be configured similar
to the Vis/NIR SCF stages. Additional imaging mirrors for astigmatism correction will be added
to the UV SCF similar to the Vis/NIR SCF. A new prism pre-disperser for the Vis/NIR SCF
monochromator made from Supracil 300 will improve the throughput out to 3 ^m.

Improvements are being studied in the SCF irradiance measurement method [95] that can reduce
the amount of time needed for the calibrations.New methods for irradiance calibration are also
being explored [96]. Continued improvements in the calibration procedures will be made by
applying the Once-is-Enough model [97] throughout the calibration service.

The 'Once-is-Enough' model is really just applying good process control techniques to our
calibration services.      For example, a transfer artifact    is    typically thought of as being well
characterized, that is, its performance is understood, including its stability.        If the same facility
and method is used, there is no need to remeasure the artifact' s stability every time it is returned
to NIST for calibration. For certain artifacts with limited lifetimes, such as lamps, it is
detrimental to take measurements that are in essence redundant.


Also the measurement system must also be 'under control', meaning that it too is well
characterized and its performance is understood.      This means that not only is the system
routinely calibrated, but its performance is monitored, for instance, with check standards. If
control parameters exceed set limits, calibrations are stopped until the system is brought back
under control.




                                                  91


11.    Acknowledgments

The development, operation, and evolution of this measurement service have involved several
NIST personnel. The major contributors over the past decades have been: Sally Bruce, Chris
Cromer, Bob Saunders; Ed Zalewski.

The authors would like to thank Tom Gentile, Jonathan Hardis, Chris Cromer, Chris Classon,
George Eppeldauer, Keith Lykke, and Steve Brown for their work with the cryogenic
radiometers, silicon trap detectors, and other transfer standard detectors. Additional thanks go to
Randy Canfield, Rob Vest, and Ping-Shine Shaw for their work with SURF III and help with UV
detector studies and measurements;     and   to   Joel Fowler for providing the transimpedance
amplifiers.


Thanks are also given to the staffs of the NIST Measurement Services Division and National
Voluntary Laboratory Accreditation Program (NVLAP) of Technology Services and the
Statistical Engineering Division of the Information Technology Laboratory for their help with
maintaining and improving the measurement service.




                                                  92


References

General Requirements for the Competence of Testing and Calibration Laboratories, ISO,
lEC, Geneva, Switzerland (2005).

F.    Hengstberger, Determination of the Spectral Responsivity of Optical Radiation
Detectors, Bureau central de la CIE, Paris, France (1984).


W. Budde,         Optical Radiation Measurements, Vol. 4, Physical Detectors of Optical
Radiation, Academic Press, New York,           NY (1983).
J.   Geist, L. B. Schmidt,       and W. E. Case, Comparison of the     laser   power and total
irradiance scales maintained by the national bureau of standards, Applied Optics 12 (1 1),
2773-1776(1973).

J.   Geist, M. A. Lind, A. R. Schaefer, and E. F. Zalewski, Spectral Radiometry:       A New
Approach Based on Electro-Optics, NBS Technical Note 954 (1977).

Preprint of sequel to NBS Technical Note 950 describing the radiometric characteristics
of the DRTIP radiometers. Unpublished work. National Bureau of Standards (1980?).

Guide to the Expression of Uncertainty in Measurement, International Organization for
Standardization, Geneva, Switzerland (1995).


M. S. A. Group, NIST Quality Manual for Measurement Services QM-1, Gaithersburg,
MD, National Institute of Standards and Technology (2006).

B. N. Taylor and C. E. Kuyatt, Guidelines for Evaluating and Expressing the Uncertainty
of NIST Measurement Results, NIST Technical Note 1297, 1994 Edition (1994).

The        NIST      Reference      on     Constants,   Units,   and   Uncertainty    website,
http:/7physics.iiist.gov/cuu/Uncertainl'y/index.html


E.    F.   Zalewski and    J.    Geist,   Siliconphotodiode absolute spectral response    self-

calibration, Applied Optics 19 (8),        1214-1216 (1980).

J.   Geist, E. F. Zalewski,  and A. R. Schaefer, Spectral response self-calibration and
interpolation of silicon photodiodes. Applied Optics 19 (22), 3795-3799 (1980).


E. F. Zalewski and C. R. Duda, Silicon photodiode device with 100         % external quantum
efficiency, Apphed Optics 22 (18), 2867-2873 (1983).


E. F. Zalewski, The     NBS Photodetector Spectral Response Calibration Transfer Program,
NBS Special Publication 250-17 (1988).

J.M. Houston and E. F. Zalewski, Photodetector spectral response based on 100%
quantum efficient detectors, in Optical Radiation Measurements II. J. M. Palmer, ed., Int
Soc for Optical Engineering, Bellingham, WA, USA, SPIE 1 109 (1989) 268-277.




                                               93


[16]   C. L. Cromer, A new spectral response calibration method using a silicon photodiode trap
       detector, Presented at the 1991 Measurement Science Conference, Anaheim,          CA (1991).

[17]   N. P. Fox, Trap Detectors and Their Properties, Metrologia 28 (3), 197-202 (1991).

[18]   J.   Geist, Current status of and future directions in silicon photodiode self-calibration, in
       Publ by Int Soc for Optical Engineering, Bellingham, WA, USA, 1 109 (1989) 246-256.


[19]   E. F. Zalewski and C. C. Hoyt, Comparison between Cryogenic Radiometry and the
       Predicted Quantum Efficiency of Pn Silicon Photodiode Light Traps, Metrologia 28 (3),
       203-206(1991).

[20]   N.    P.   Fox, Radiometry with cryogenic radiometers and semiconductor photodiodes,
       Metrologia 32 (6), 535-543 (1996).


[21]   A. C. Parr, A National Measurement System for Radiometry, Photometry, and Pyrometry
       Based Upon Absolute Detectors, NIST Technical Note 1421 (1996).

[22]   T. R. Gentile,    J.    M. Houston, J. E. Hardis, C. L. Cromer, and A. C. Parr, National
       Institute    of Standards and Technology high-accuracy cryogenic radiometer, Applied
       Optics 35 (7), 1 056- 1 068 ( 1 996).


[23]   J.   M. Houston and J. P. Rice, NIST reference cryogenic radiometer designed for versatile
       performance, Metrologia 43 (2), S31-S35 (2006).


[24]   T. R. Gentile,    J.    M. Houston, and C. L. Cromer, Realization of a scale of absolute
       spectral response using the national institute of standards and technology high-accuracy
       cryogenic radiometer. Applied Optics 35 (22), 4392-4403 (1996).


[25]   T. C. Larason, S. S. Bruce, and C. L. Cromer, The NIST high accuracy scale for absolute
       spectral response from 406      nm to 920 nm. Journal of Research of the National Institute of
       Standards and Technology 101 (2), 133-140 (1996).


[26]   G. P. Eppeldauer and D. C. Lynch, Opto-mechanical and electronic design of a tunnel-
       trap   Si radiometer, Journal     of Research of the National     Institute   of Standards and
       Technology 105 (6), 813-828 (2000).

[27]   S.   W. Brown, G. P. Eppeldauer, and K. R. Lykke, Facility for spectral irradiance and
       radiance responsivity calibrations using uniform sources. Applied Optics 45 (32), 8218-
       8237 (2006).

[28]   H. J. Kostkowski and F. E. Nicodemus, An Introduction to the Measurement Equation,
       Chapter 5 in Self-Study Manual on Optical Radiation Measurements: Part I, Concepts,
       NBS Technical Note 910-2 (1978).

[29]   H. J. Kostkowski, The Relative Spectral Responsivity and Sht-Scattering Function of a
       Spectroradiometer, Chapter 7 in Self-Study Manual on Optical Radiation Measurements:
       Part I, Concepts,      NBS Technical Note 910-4 (1979).




                                                   94


[30]   R. Kohler, R. Goebel, R. Pello, and J. Bonhoure, Effects of Humidily and CI caning on
       the Sensitivity of Si Photodiodes, Metrologia 28 (3), 21 1-215 (1 991 ).


   ]   F. L. Pedrotti and L. S. Pedrotti, Introduction to Optics, Prentice Hall,         Englewood Cliffs,
       NJ(1993).

   ]   E. Hecht and A. Zajac, Optics, Addison- Wesley, Reading,       MA   ( 1   987).


   ]   J.   B. Shumaker, Introduction to Coherence in Radiometry, Chapter 10 in Self-Study
       Manual on Optical Radiation Measurements: Part I: Concepts, NBS Technical Note 910-
       6(1983).

[34]   J.   L. Gardner, Astigmatism Cancellation in Spectroradiometry, Metrologia 28 (3), 251-
       254(1991).

   ]   F. Leiand J. Fischer, Characterization of Photodiodes in the UV and Visible Spectral
       Region-Based on Cryogenic Radiometry, Metrologia 30 (4), 297-303 (1993).

   ]   R. Kohler, R. Goebel, and R. Pello, Report on the International Comparison of Spectral
       Responsivity of Silicon Detectors, (CCPR/94-2), Bureau International des Poids                   et
       Mesures, Cedex, France, July 27, 1994.


   ]   J.   M. Bridges and W. R. Ott, Vacuum Ultraviolet Radiometry        - Argon Mini- Arc
                                                                                 3.                   as a
       New Secondary Standard of Spectral Radiance, Applied Optics 16 (2), 367-376 (1977).

   ]   G. Eppeldauer and J. E. Hardis, 14-Decade Photocurrent Measurements with Large- Area
       SiHcon Photodiodes at Room-Temperature, Applied Optics 30 (22), 3091-3099 (1991).

   ]   G. P. Eppeldauer, Optical Radiation Measurement with Selected Detectors and Matched
       Electronic Circuits Between 200 nm and 20 ^m, NIST Technical Note 1438 (2001).


   ]   R. Goebel, R. Pello, R. Kohler, P. Haycocks, and N. P. Fox, Comparison of the BIPM
       cryogenic radiometer with a mechanically cooled cryogenic radiometer from the NPL,
       Metrologia 33 (2), 177-179 (1996).


   ]   R. Kohler, R. Goebel, R. Pello, O. Touayar, and J. Bastie, First results of measurements
       with    the   BIPM   cryogenic   radiometer      and   comparison with the         INM   cryogenic
       radiometer, Metrologia 32 (6), 551-555 (1996).


   ]   R. Goebel, R. Pello, K. D. Stock, and H. Hofer, Direct comparison of cryogenic
       radiometers from the BIPM and the PTB, Metrologia 34 (3), 257-259 (1997).


   ]   J.   E. Martin, N. P. Fox, and P. J. Key,   A cryogenic radiometer for absolute radiometric
       measurements, Metrologia 21 147-155 (1985).

   ]   L. P. Boivin    and K. Gibb, Monochromator-based cryogenic radiometry at the NRC,
       Metrologia 32 (6), 565-570 (1996).




                                                   95


K. D. Stock, H. Hofer, J. G.   Romero, L. P. G. Galvan, and W. Schmid, Cryogenic
                                       S.

radiometer facility of the CENAM and first international comparison, Metrologia 37 (4),
269-271 (2000).

T. C. Larason, S. S. Bruce, and A. C. Parr, Spectroradiometric detector measurements             :




part      1                 and part Il-visible to near-infrared detectors, NIST Special
              -ultraviolet detectors
Publications 250-41, U.S. Government Printing Office, Washington, DC (1998).


P. S.Shaw, K. R. Lykke, R. Gupta, T. R. O'brian, U. Arp, H. H. White, T. B. Lucatorto,
J.    Dehmer, and A. C. Parr, Ultraviolet radiometry with synchrotron radiation and
     L.
cryogenic radiometry, Apphed Optics 38 (1), 18-28 (1999).

P. S. Shaw, T. C. Larason, R. Gupta, S. W. Brown, R. E. Vest, and K. R. Lykke, The new
ultraviolet spectral responsivity scale based on cryogenic radiometry at Synchrotron
Ultraviolet Radiation Facility III, Review of Scientific Instruments 72 (5), 2242-2247
(2001).


P. S.         Shaw, T. C. Larason, R. Gupta, S. W. Brown, and K. R. Lykke, Improved near-
infrared spectral responsivity scale, Journal of Research of the National Institute of
Standards and Technology 105 (5), 689-700 (2000).


R.    C. Paule and         J.   Mandel, Consensus Values and Weighting Factors, Journal of
Research of the National Bureau of Standards 87 (5), 377-385 (1982).

S. W. Brown, Personal communication, NIST (2006).


E. M. Gullikson, R. Korde, L. R. Canfield, and R. E. Vest, Stable silicon photodiodes for
absolute intensity measurements in the             VUV and soft x-ray regions, Journal of Electron
Spectroscopy and Related Phenomena 80 313-316 (1996).

K. D. Stock, Internal Quantum Efficiency of Ge Photodiodes, Applied Optics 27 (1), 12-
14(1988).

A. R. Schaefer, E. F. Zalewski, and J. Geist, Silicon Detector Nonlinearity and Related
Effects, Applied Optics 22 (8), 1232-1236 (1983).


R. Austin, Personal communication, Gamma Scientific (1997).


T. C. Larasonand S. S. Bruce, Spatial uniformity of responsivity for silicon, gallium
       germanium, and indium gallium arsenide photodiodes, Metrologia 35 (4), 491-
nitride,
496(1998).

NIST              Policy        on     Reporting        Measurement      Uncertainty      website,
htt p:/7ts.n!st.aov/MeasuremeiitServices/X':alibrations/'po1icvxfm#un^             (2007).

E. F. Zalewski, Radiometry and Photometry, Ch. 24 in Handbook of Optics, vol. 2                  :




Devices, Measurements, and Properties, M. Bass, E. W. Van Stryland, and D. R.
WilHams, eds., McGraw-Hill, New York (1995) Find pages for Ch. 24.




                                               96


C. L. Wyatt, Radiometric Calibration: Theory and Methods, Academic Press, New York,
NY (1978).
J.   L. Gardner, Uncertainty Estimates in Radiometry, Ch. 6 in Optical Radiometry, A. C.
Parr, R.   U. Datla, and J. L. Gardner, eds., Elsevier Academic Press, Amsterdam (2005)
291-325.

G. P. Eppeldauer, G. Sauter, and J. L. Gardner, Uncertainties of Spectral Responsivity
Measurments, in Proceedings of the CIE Symposium on Measurement Uncertainty, 2006,
A. Sperhng, ed., CIE Central Bureau, (2006) 133-138.

R. D. Saunders andJ. B. Shumaker, Apparatus Function of a Prism-Grating Double

Monochromator, AppHed Optics 25 (20), 3710-3714 (1986).

N. M. Durant and N. P. Fox, Evaluation of solid-state detectors for ultraviolet radiometric
applications, Metrologia 32 (6), 505-508 (1996).


R. Goebel, R. Kohler, and R. Pello, Some effects of low-power ultraviolet radiation on
silicon photodiodes, Metrologia 32 (6), 515-518 (1996).


G. P. Eppeldauer, Long-Term Changes of Silicon Photodiodes and Their Use for
Photometric Standardization, Applied Optics 29 (15), 2289-2294 (1990).

L. R. Canfield, J. Kemer, and R. Korde, Stability and Quantum Efficiency Performance
of Silicon Photodiode Detectors in the Far Ultraviolet, Applied Optics 28 (18), 3940-
3943 (1989).

R. Korde and J. Geist, Quantum Efficiency Stability of Silicon Photodiodes, Applied
Optics 26 (24), 5284-5290 (1987).


R.  Korde and J. Geist, Stable, High Quantum Efficiency, UV-Enhanced Silicon
Photodiodes by Arsenic Diffusion, Solid-State Electronics 30 (1), 89-92 (1987).

K. D. Stock, Spectral Aging Pattern of Carefully Handled             Silicon   Photodiodes,
Measurement 5 141-144 (1987).

K. D. Stock and R. Heine, On the Aging of Photovoltaic Cells, Optik 71         (4),   137-142
(1985).


    Shaw, R. Gupta, and K. R. Lykke, Stability of photodiodes under irradiation with a
P. S.
157-nm pulsed excimer laser, Apphed Optics 44 (2), 197-207 (2005).

U. Arp, P. S. Shaw, R. Gupta, and K. R. Lykke, Damage to solid-state photodiodes by
vacuum ultraviolet radiation. Journal of Electron Spectroscopy and Related Phenomena
144 1039-1042 (2005).

W. Budde, Multi-Decade Linearity Measurements on Si Photo-Diodes, Applied Optics
18 (10), 1555-1558 (1979).




                                        97


J.   L. Gardner and F.        J.   Wilkinson, Response-Time and Linearity of Inversion Layer
Silicon Photodiodes, Applied Optics 24 (10), 1531-1534 (1985).


A. L. Migdall and C. Winnewisser, Linearity of a Silicon Photodiode at 30 Mhz and Its
Effect on Heterodyne Measurements, Journal of Research of the National Institute of
Standards and Technology 96 (2), 1 43- 1 46 ( 1 99 1 ).


H.   W. Yoon, J. J. Butler, T. C. Larason, and G. P. Eppeldauer, Linearity of InGaAs
photodiodes, Metrologia40 (1), 154-158 (2003).


K. D. Stock,       Morozova, L. Liedquist, and H. Hofer, Nonlinearity of the quantum
                    S.

efficiency of Si reflection trap detectors at 633 nm, Metrologia 35 (4), 451-454 (1998).


H.-M. Chen, Beamconjoiner Characteristics and Linearity Measurements of Optical
Radiation Detectors, University of Alabama in Huntsville, MSE Thesis (1992).

R. D. Saunders and J. B. Shumaker, Automated Radiometric Linearity Tester, Applied
Optics 23 (20), 3504-3506 (1984).

NIST Quality System website, http:/7ts. iiist.gov/qualitysystem/ (2007).

General Requirements for the Competence of Testing and Calibration Laboratories,
NCSL International, Boulder, CO (2005).

T. C. Larason, The Radiometric Physics Division's Efforts at Building a Quality System
Based on ISO/IEC Guide 25, Presented at the Asociacion Mexicana De Metrologia, A. C.
1994 Conference, Acapulco, Mexico (1994).

S. S. Bruce and T. C.        Larason, Building a Quality System Based on ANSI/NCSL Z540 1
1994       -    An Effort by the                         NIST, Proc. National
                                        Radiometric Physics Division      at

Conference of Standards Laboratories 1995 Workshop and Symposium, Dallas, TX
(1995)     .




S.   S.    Bruce and T. C. Larason, Developing Quality System Documentation Based on
ANSI/NCSL Z540- 1-1994 ~ The Optical Technology Division's Effort, NISTIR 5866
(1996)     .




W. Mendenhall and S. Terry, Statistics for Engineering and the Sciences, Dellen Pub.
Co., San Francisco,         CA (1992).
R. Kohler, R. Goebel, and R. Pello, Results of an international comparison of spectral
responsivity of silicon photodetectors, Metrologia 32 (6), 463-468 (1996).


L.    P.       Boivin and    S.    S.   Bruce,   A bilateral comparison
                                                            of spectral responsivity
measurements in the spectral range 250 nm to 1800 nm between the NIST (USA) and the
NRC (Canada), Metrologia 40 (I), S45-S49 (2003).
International       Bureau of Weights and Measures (BIPM)             Key Comparison Database
website, htt p://kcdb.bipm.org/ (2008).




                                                   98


p.  Kuschnerus, H. Rabus, M. Richter, F. Scholze, L. Werner, and G. Ulm,
Characterization of photodiodes as transfer detector standards in the 120 nm to 600 nm
spectral range, Metrologia 35 (4), 355-362 (1998).


R. Gupta, K. R. Lykke, P. S. Shaw, and J. L. Dehmer, Characterization of UV-lnduced
Radiation    Damage to   Si-Based Photodiodes, in Ultraviolet Atmospheric and Space
Remote Sensing     :Methods and Instrumentation II, G. R. Carruthers and K. F. Dymond,
eds.. Society of Photo-optical Instrumentation Engineers, SPIE 3818 (1999) 27-33.


L. Werner,     Ultraviolet stability of silicon photodiodes, Metrologia 35 (4), 407-411
(1998).


J.M. Houston and T. C. Larason, Spectral Responsivity Changes in Si Photodiodes
Induced by UV Radiation, Unpublished work. National Institute of Standards and
Technology (2007).

P. S.   Shaw, T. C. Larason, R. Gupta, and K. R. Lykke, Characterization of UV detectors
at   SURF III (invited). Review of Scientific Instruments 73 (3), 1625-1628 (2002).

R. Korde, C. Prince, D. Cunningham, R. E. Vest, and E. Gullikson, Present status of
radiometric quality silicon photodiodes, Metrologia 40 (1), S145-S149 (2003).


T. C. Larason, S. W. Brown, G. P. Eppeldauer, and K. R. Lykke, Responsivity calibration
methods for 365-nm irradiance meters, IEEE Transactions on Instrumentation and
Measurement 50 (2), 474-477 (2001).

T. C. Larason   and Y. Ohno, Calibration and characterization of UV sensors for water
disinfection, Metrologia 43 (2), 151-156 (2006).


G. T. Eraser, C. E. Gibson, H. W. Yoon, and A. C. Parr, "Once is enough" in radiometric
calibrations. Journal of Research of the National Institute of Standards and Technology
112 (1), 39-51 (2007).




                                          99




Appendix A:            Sample Calibration Report




                                                                            UlUrrEO STATES DEPARTMENT OF COMMERCE
                                                                            National Institute of Standards and Technology




                                                          for


                            namamatsu StJiconPhotodiode Model S2281, S/N UMU

                                                      Issued to:


                                                Big-time Laborator)'
                                             Atm.: Dr. Aiyssa Scientist
                                                1 00 Laboratory Road


                                          Caisbratiori Citv,   CA xxxxx-xxxx
                          (See your Purchase Order No. ##-###. dated August 10. 2007)

       1 .   Description of CalibratioB Material

       llie test photodiode, serial number H###, is a If amamatsu model S22S I silicon photodiode in a
       2 in diatueier anodized alummuni mousl. The active area of the photodiode is         ' -   1   cm'.

       2.    Description of CallbratioM

       The spectral radiant power responsivity of the test photodiode was deienirined horn .'^50 nni to
       1   100 mil in 5 nm increments by comparisons to silicon photodiode working standards, H630 and
       H633. using     the monochrotuator-based NISI Visible to Near-hifrared Spectral Comparator
       Facility (V'is/IMIR SCF) |1J,
                                   The spectra! comparisons between the test photodiode and working
       standard photodtodes were perTormed lining a double monoehroniator iUuniinated by a qnortz-
       halogen lamp as the tunable monockromatic soitrce. The circular e.Kit aperture of Uie Vis-'NIR
       SCF moBOehromator was imaged {          on the test phot(.>diode resulting in a beam diameter of
       1 .! mm at the diode. The beam was centered on, and underfilled, tlie photosensitive area.

       The waveietifth scale of the monochromator was cahbr-ated with se\'ei-ai laser and emission lines
       to within an imcettainty of a- 0.1. nm t>ver the entire spectral range. The bandpass {TWfiM) of
       the monoehrtimator was 4 nm. The short-circuit photocurrent from the lest phottrdiode and each
       workitia standard photodiode was tneasured with a calibrated tnnisimpedance ainplilier. Beam
       power tluctuations were monitored whh a beam.sphtter and silicon photodiode. The si)ectral
       radiant power responsivity scale is based on the NIST reference absolute cryogenic radiometer,
       'fhe laboratory temperature during this calibration was 23.8 *C     0.5 'C.
                                                                          .-i:




       Calibration Date: September 25, 2007
       NIST Test No.: S44 -',.;^,;»?-07




                                                         A-1


                                                                                                                                                                                              .




REPORT OF ( AIJBRATION                                                                                                                                            Manufacturer: Ilamamatsw
NISI' Test 4 39073C - Spectral RespDn*.i\-ity                                                                                                                                                           Model #: S2281
Big-time Laboratory                                                                                                                                                                                      Serial #;   HMM
Tlif spatial uniformity of the responsixity across the test photodiode phtnosensitivc area was
measured at 500 iniii using the described comparaKir liicility. The unilbrnmy was. measured in
0.5 mm increments using a l.l                    mm
                                    diatneter beam.


3, Re.<iults of C'aHbration


The spectra] radiaat power resp<msivit"y of the lest photodiode is listed iii .'\.-W at each
uavekiisrh in Tabk^ i and is plotted in Fig. 1. The uncertainty in the NIST spectral radiatit:
power responsivtty scale is described in Rel'. 1. llie relative expanded unceilainty {/; 2) for
this measurement is hsted at each wav elength m Table         and plotted in Fig 1. The uncertainty                     f



budget of this spectral power re.sponsi\ ity calibration is summarized in Table 2.

Figure 2a is a plot of the uniformity of the test photodiode at 500 nm showing 0,2       contours of                                                                                                     %
the tiex iations from the responsivity al the pln»todiode center, f igure 2b is a .^-dimensional plot
showing the respoiisivity relatiie to the center of the photodiode.


              06       '"i"'r"»"'r"')'                                                                                                                                                            'j
                                                                                                                                                                    T     '
                                                                                                                                                                                  '       '




                                             Povvei-Rcsponsivin-                                       W]           ^^^^^
              OA                                                                                                                                                                                          2.0




                                                                                                                                                                                      -
                                                                                                                                                                                          »               1.5

                                                                                                                                                                     :
                                                                                                                                                                              '
                                                                                                                                                                                          *       I
                                                                                                                                                                     ^'                            *.

                                                                                                                                                                    s
              0 2
                                                                             \        Relative Expanded                                          ;                k
                                                                                                                                                                    f-                        V           1,0

                                                                                                                                                                                                  »
                                                         \                   \
                                                                                          Uncertainty ["J^-]                                     ;
                                                                                                                                                              g                                   J
              0   1

                       r          %                                                                                                                                                                       0:5




                                    !    1   )   <   t   1   >   1   1   >   )   1    t   <   I    1   1    !   1   1       !   I   1   t   i    1    !   t   t      (    1       1       1       i"      0.0
              0.0

                      300         406                500                  <500                    70ft                  800                     900                1000                           1100

                                                                                     Wavck'tigth [nm                            \




     Figure 1- Spectral power responsiv-jty of Ilamamatsu sihcon photodiode model 82281,




Calitetion Date: Sej^tember 25, 2007
NIST Test. N'o.; 844/^f#####-07                                                                                                                                                                                 Page 2 of 8




                                                                                          A-2


                                                                                1




REPORT OF C AIJBRATiON                                                  Manufacturer: Hamaniatsu
NIS I Test # 39073C - Spectral Respoiisivity                                            Model ^: S2281
JBig-Ume Laboratory                                                                      Serial   lititit;



                                                 I   aWe I
   Spectral power l esponsivify of MamaniatKu silicon piiotodiode moilel S2281. S/N H###


                       Spectral    ReliUhe                             Spectral             Rehtlive
                       power      expanded                             power               expanded
 Wavelengih      respoiisi^itv
                             '    uiiccrlainty          Wavelength   rcsponsivity         uncertainly
    InaiJ        ...
                       iA/WJ      (A--2)[%J                [nmj        IA/WJ              (k " 2) [%}
                       ^--^j^^-
                                                      P" """550
                                                                                    '
     35*0                              0.70                            'y_2g76               0722
     355               0.1556          0.66                  555       0.2905                0.22
     360               0.1533          0.62                  560       0.2934                0.22
     365               0.151!          0.60                  565       0.2962                0.22
     370               0.1526          0.58                  570       0.299                 0.22
     375               0.1572          0.58                  575       0.3020                0.22
     380               0.1636          0.58                  580       0.3049                0.22
     385               0,1705          0.52                  585       0.3077                0.20
     390               0.1769          0.48                  590       0.3106                0.20
     395               0,1824          0.44                  595       0,3134                0.20
     400               0.1870          0.42                  600       0,3162                0.20
     405               0.1908          0.40                  605       0,3191                0.20
     410               0.1953          0.36                  610       0,3219                0.20
     415               0.1996          0.34                  615       0..3247               0.20
     420               0.2037          0.34                  620       0,3275                0.20
     425               0.2076          0.32                  625       0.3303                0.20
     430               0.2114          0,30                  630       0.3332                0.20
     435               0.215!          0.30                  635       0.3360                0.20
     440               0.2187          0.2$                  640       0.3387                0.20
     445               0.2222          Q2H                   645       0..3416               0.20
     450               0.2257          0.26                  650       0.3443                0.20
     455               0,229,1.        0.26                  655       03471                 0,20
     460               0.2325          0.24                  660       0.3499                0.20
     465               0.2358          0.24                  665       0,3527                0.20
     470               0.2390          0.24                  670       0..3555               0.20
     475               0.2422          0.24                  675       0.3582                0.20
     480               0.2454          0.24                  680       O..36I0               0.20
     485               0.2485          0.22                  685       0.3638                0.20
     490               0.2517          0.22                  690       0..3666               0.20
     495               0.2548          0.22                  695       0..3693               0.20
     500               0.2578          0.22                  700       0.3721                0.20
     505               0,2609          0.22                  705       0.3748                0.20
     510               0.2639          0.22                  710       0.3776                0.20
     515               0.2669          0.22                  715       0 ^804                0.20
     520               0.2699          0.22                  720       0.3831                0.20
     525               0 2*'29         0.22                  725       0.3859                0.20
     530               0^2758          0.22                  730       0.3S86                0.20
                                           ^'^
     535               0.27S8          0                     735       0.3914                0.20
     540               0.2817          0.22                  740       0.3941                0.20
     545               0,284?          0.22                  745       0,3968                0.20




Calibration Date: September 25, 2007
NISI Test No.: 844/###^##-07                                                               Page 3 of S




                                                 A-3


                                                                                                                   ,




REPORT OF C"ALIBRATION                                                              Maiiuiljccurer: Hamamami
NIS r l est # 39073C - Spectral Responsivity                                                     Model #: S228}
Big-tjme Laboratory                                                                               Serial. #r      H###

                                           Tsible 1 (coHt.)
  Spectral pom'i- responsivity of IIt<inamiitsu silicon pliotodiodc model S2281, S/N H###

                   Spectral            Relative                                    Spectral          Relative
                      power        t'xj>anded                                       power            expanded
 Wavelength      rcsponsi\iiy     uiucitamsy            Wavelength               respoiisivilv      unecilatnlv
                                                           Inra]
"~750"              (0996
                                 '"^
                                        0.20               925
                                                                       ...   .



                                                                                   0.4951                0.20
     755            0.402.^             0.20               930                     0,4969                0,20
     760            0.4050              0.20               935                     0.4993                0.20
     765            0.4078              0.20               940                     0.5020                0.20
     770            0.4! 05             0.20               945                     0,5040                0.20
     775            0.413.3             0,20               950                     0,5057                0.20
     780            0.4160              0.20               955                     0.508                 0.66
     785            0.4187              0-20               960                     0.509                 0.70
     790            0.4215              0.20               965                     0.510                 0,76
     795            0.4242              0.20               970                     0.510                 0,82
     800            0.4269              0.20               975                     0.510                 0,86
     805            0.4297              0.20               980                     0.509                 0.92
     810              0.4.^24           (,>.20             985                     0.507                 0.98
     815              0.4351            0.20               990                     0.503                 1,0
     820              0.43 7S           0,20               995                     0.499                 1,1
     825              0,4406            0.20               1000                    0,493                 1,2
     S30              0.4433            0.20               1005                    0.485                 L2
     835              0.4460            0.20               1010                    0,475                 1.3
     840              0.4487            0.20               1015                    0464                  14
     845              0.4515            0.20               1020                    0,450                 1.4
     850              0.4542            0,20               1025                    0,435                 1,5
     S55              0.4569            0.20               10.30                   0.417                 1.6
     860              0.4597            0.20               1035                    0.396                 1.7
     865              0.4623            0.20               1040                    0,374                 1.8
     870              0.4650            0.20               1045                    0.350                 1.9
     $75              0.467S            0.20               1   050                 0.325                 2.0
     880              0.4704            0.20               1055                    0.299                 2.2
                                                                                                             '>
     885              0.4732            0,20               1060                    0.271
                                                                                                         2
     890              0.4759            0,20               1065                    0.245                     '5
     895              0.4786            0.20               1   070                 0.226                 2,4
     900              0.4814            0.20               1075                    0.207                 2,6
     905              0.4841            0.20               1 080                   0.190                 2.6
     910              0.4868            0.20               1085                    0.173                 2,5
     915              0.4895            0.20               1 090                   0,157                 2,8
     920              0,4923            0.20               1
                                                               09."^               0.142                 2 8
                                                           !   100                 0.128                 VO




Calibration Dale: September 25, 2007
NIST Test No.: 844/#####s-07                                                                         Page 4 of 8




                                                  A-4


REPORT OF C-AIJBRATION                                                        Manufacturer: Hamainatsu
NIST Test    tt   39073C - Spectral Responsivify                                         M.nk)          S228   1.



Biy-time Laburatory                                                                        Scn.il   -
                                                                                                        Htiftfi




                                                               1.010
                                                                 005
                                                               1.000
                                                                         Relative Rcspoash'iiy

                                                              0 090



    y |nim                                          X [nun]



 Figure 2b.       Siirfitce pkiE ul'dse i^'sponsiviiy relative to the center of phoiodiode for Haniamaisu
                  siUcoti phi>tod)t>de model S2281, S/1Si H### at 500 nni; 0.5 mni/Siep.




Califoration Date: September 25. 2007
NIST Test No..; 844/##f???#f?-07                                                              Pace 5 of 8




                                                    A-5


                                                                                                                                       1                1




        REPORT OF CALIBRATION                                                                               Mainilacutrer: Hamamats.ii
        HIST Test # 39073C • Spectral Responsmty                                                                             Model #: S228
        Big-time Laboratoty                                                                                                       Serial


                                                                               Tabic 2
Spectral pawei- fespoiislvity ijiiffrtaiiity butlget summary for Hamautatsu Mioclel S2281, S/N H###

                                                               iH^iii c.i.:!i >:<>

                                                                                                                                               Rtlatlvv
                 V» WS           fiistdsicr.   Vtt. \VS..!0.      & Vii WS                                 i>!!!!y isuii

                csiifcjiBisjti                   BIOS';! Ulf                                                 OtliCl                           aacfi-iaiiuv
Vi'ave&isstf)                                                                                    *!;(i:n                   ttm      latuty

                           B      Type A         Type A             Type 8             Jypi it   Type B     Tyjx; A              t%|
    350            0.30            0.03            0.0,1              O.OfS             0,01     0,02         0.17               o.i.s:          0,70

    s75            0 25            0 01            001                0.06              0,09     0,01         0.10               0,2'>           0.58

    401)           O.SS            0 l»            0,01               0.06              <!.06    0,01         0,05               0,21            0,42

    42?            0. 1-4          0.00            0,00               0-OiS             0,04     0,00         0.03               O.IS            0.J2

    450            0,11            0,00            0.00               0.0<'            0.03      0,00         O.OS               0.13            0.26
    4''5           0.10            O.Mi            0,00               0,06              0.03     O,0<.*       O.Oi               0,J2            0,24

    300            0.09            O.tK!           0,00               0.06              0,03     0,0i5        0.01               0.1             0.22

    525            0 09            0.00            o.oo               0.06              0.02     0.00         O.OJ               O.ti            0.22

    550            O.OS            O.M             0,00               0.06              o,o:     0,00         0,01               o,u             0.22

    575            0.08            0.00            0.00               0,06              0.02     0,00         0 0!               o.u             0.22

    600            &M              0,00            0.00               0.06              0.02     0,00         0.01               O.M)            (t.20

                   0.08            o.m             0.00               0.06              0,03     0.(K!        O.OI               0.10            0.20

    «30            O.OS            (ym             0.00               O.OS              0.02     0,00         0.0J               o.to            0.20

    &7'i           O.OS            0iX>            i)M)               0.06              0.02     0.00         O.OI               O.iO            0.20

    7t)t)          O.OS             0.(tti         0.00               0.06              0,03     o,w          0,01               O.JO            0.20
    735            om              ot»             0.00               0.06              O.Oi     0,00         0,01               0.10            0.20

    750            OOSs             0.(K>          0,00               0.06              0.01     0.00         0.01               0.10            0.20

    775            0.0«             0.(H>          0,00               0.06              0,01     (i.m         0,<ii!             0.10            0,20

    mi             oos              o.oo           0 00               0.06              0.01     o,«x>        001                O.lfl           0.20

    B25            0,0!*            O.iXi          0,00               0,06              0.«£     0,00         0.01               O.IO            0.20

    *i50           o.os             0{»i!          0.00               0,06              0,01     i'iM         O.OI               O.iO            0.20
    87 s            om              ooo            0.00               0,06              0,01     ooo          001                0.10            0.20

                   Q.m              0.(.H>         0.00               0.06              0,01     0,0i,>       0.01               0.1»            0.20

    n5              o.os            0.tX»          0.00               0 06              0,01                  0.01               0.10            0.20

                    o.«w            0 (K!          O.Ofi              0.06              O.tXi    0.00         0,01               0.10            0.20

    975             0,,1?           OMi            0.00               0,06              0.01     o.ei         OiM                0,43            OM
                    0.57            0 00           0.00               0,06              0,05     0.01         &M                 0.5S             1.2

    1025            0 70            0(>0           0.0(,i             o.oe              0.11     0.02         0.2.1              0.75
    1050            0,9 i           OM             0,00               0.06              O.IS     0,02         0.37                1.0             2.0

    1075             1.1            Om             0 1)0              0 06              0.!7     0.02                             1.3             2.6

    i   im           1.3            ami            0 0(i              0,0<-             0 i'5    0.0.^        0 5S                1.5             i.o




        CaJibration Date; Seplt;)«ber 25. 2007
        NIST T«*{ No.: i:44'«-'-«--<«^-07                                                                                                  Paae6of8




                                                                                     A-6


REPORT OF C AI JBRATION                                                    Manufacturer: Hamamatsu
NIS I Test P 39073C - Spectral Responsivity                                           Model #: S228I
Big-timc Laboratory                                                                     Scnal fi: imn

4.    General Intbrmatioii

TUe uncertainty of the specira! radiant pow er resptuisivity w ill be hiraer than reported in Sec. 3 if
the inadiation      geometry is sigHificantly diflercnt from the test conditious described in Sec. 2.
The uncertainty will also increase if the innbient temperature ib s-ignificantly diflereni from
reported in section 2 (The temperature coefficient of this photodiode is typically less than
0.01   %/   in the 380 nm to 900 nm region and increases outside this region.). Such uncertainty
components should be e\-ahiated by the customer. Ihe spectral responsl^'lty of photodiodes is
subject to drift over time. l*eriodic calibration is recommended.


Tlie appetidix pnn ides v>perating instructions for the test photodiode.


This report sliall not be reprcxiuced, except ui full, without the w ritten approval of NIST.



Prepared by:                                            RcNiewed by:




Jeanne     M Houston
             .                                          Thomas C. Larason
Optical Technology Division                             Opiical Technology Division
Physics Laboratory'                                     Physics Laboratory
(301) 975-2327                                          (301)975-2334



Approved by:




Yoshihiro Ohno
For the Director.
National Institute of Standards and Feehiiolagy
(301)975-2321

References:

|lj        T, C,   Larason and j. M. llouslon, Spectroradiometric detector measurements: part           1-

           ultraviolef detectors  and part il-vjsjble to near-infrared   detectors, Natl,   Inst.   Stand.
           Technol,,. Spec, Publ, 250-41 2007 revision (2(X)7).




Caltbratioit Date: September 25. 2007
NIST Test No.; S44^##^###-07                                                                Page 7 of 8




                                                  A-7


REPORT OF C ALIBRATION                                                     Mamifacmrer: Hams»matsu
NIS r Test f? 39073C - Spectral Responsivity                                        M.odeT#: S2281
Big-time Laboraton'                                                                     Serial #: H##f?


AppewtHx:      <>PERATt>SG INSTRl C TIONS FOR NIST {>HO I OIMOOE

Tiie NIST characteiizec! phoU>diode coa.sis.ts of a silicon phoiodiode *A ith a quanz   u iiidou and a
BNC connector.
A.     Hie phoiodiode should be rigidly mounied on a dxiaJ-axis tik mount such that the
       photodiode can be tiUcd about twu orthogonal axei>. The photcKiiode *.hotiId be adjusted
       to be perpendicular to the incident radiatioii.


B.     The incident beam ol" radiation should be smaller than the active area, and shoiik! be
       centered ja the photodiode acii\-e area.


C.     lire phoiodiode should be comiected with a        BNC cable to an electrometer grade amplifier
       (iran.snnpedance amplifier) which nieasnrcs the cunens from ihc photodiode.


D.     The diode window can be cleaned with lens tissue and spectral grade solvent.




Calibration Date: SejUcn-iher 25, 2007
NIST Test No.; 844    -r ^;   -.^-07                                                       Page 8 ol' 8




                                                  A-8


Appendix B:             Bibliography

Optics


E. Hecht, Optics, 2nd edition, Addison- Wesley Publishing Company, 1 987.


F. L. Pedrotti   and L. S. Pedrotti, Introduction to Optics, 2nd edition. Prentice Hall, Englewood
Cliffs, NJ, 1993.


F.   A. Jenkins and H. E. White, Fundamentals of Optics, 4th edition, McGraw-Hill, New York,
NY, 1976.

M. Bom and E. Wolf, Principles of Optics, 6th (corrected) edition, Pergamon Press, Oxford,
England, 1993.

Applied Optics and Optical Engineering,          Vol.   V,   Optical Instruments, R. Kingslake, editor,
Academic Press, San Diego, CA, 1969.

D. C. O'Shea, Elements of Modern Optical Design, Wiley, New York, NY, 1985.

W. J. Smith, Modern Optical Engineering, 2nd edition, McGraw-Hill, New York, NY, 1990.

Military Handbook 141, Optical Design, U. S. Department of Defense, Washington, D. C, 1962.


Handbook of Optics,      Vol.   I and II, 2nd edition, M. Bass, editor-in-chief, McGraw-Hill, New
York, NY, 1995.

The Optics Problem Solver, Research and Education Association, Piscataway, NJ, 1990 revision.

E. Hecht, Schaum 's Outline of Theory and Problems of Optics, McGraw-Hill, New York, NY,
1975.


Detectors and Amplifiers


Determination of the Spectral Responsivity of Optical Radiation Detectors, CIE Publication 64
(Commission Internationale de I'Eclairage, Paris, 1984). Available for sale on-line through the
International Commission on Illumination (CIE) website, http:/Avww.cie.co.at/cie/        .




E. L. Dereniak and D. G. Crowe, Optical Radiation Detectors, Wiley, New York, NY, 1984.


E. L. Dereniak and G. D.        Boreman, Infrared Detectors and Systems, Wiley, New York, NY,
1996.


G. H. Rieke, Detection of Light:          from   the    Ultraviolet to   the Submillimeter,   Cambridge
University Press, New York, NY, 1994.


J.   D. Vincent, Fundamentals of Infrared Detector Operation and Testing, Wiley, New York,
NY, 1990.




                                                   B-1


T. M. Frederiksen, Intuitive Operational Amplifiers, McGraw-Hill,         New York, NY, 1988.

J.   G. Graeme, Photodiode Amplifiers:         Op Amp Solutions, McGraw-Hill, New York, NY, 1996.

D. L. Terrell, Op Amps:      Design, Application,       and Troubleshooting, Butterworth-Heinemann,
Newton, MA, 1996.

P.   Horowitz and W. Hill, The Art of Electronics, 2nd edition, Cambridge University Press, New
York, NY, 1989.

S. M. Sze, Physics of Semiconductor Devices, 2nd edition, Wiley,         New York, NY, 1981.

S. M. Sze, Semiconductor Devices, Physics and Technology, Wiley,          New York, NY, 1985.

Radiometry

Optical Radiometry, A. C. Parr, R. U. Datla, and J. L. Gardner, editors, Elsevier Academic Press,
New York, NY, 2005.

Reliable Spectroradiometry, H.       J.   Kostkowski, Spectroradiometry Consulting, La Plata,    MD
(1997).


The Self-Study Manual on Optical Radiation Measurements (NBS 910-1 through 910-8)
website, http:/7physics. nist.gov/Divisioiis/Div844/maniial/studvmanuai.htmJ (2007 ).


Optical Radiation Measurements, F. Grum and C. J. Bartleson, editors. Vol. 1:          Radiometry, F.
Grum and R.      J.   Becherer;   Vol.    4:    Physical Detectors of Optical Radiation,   W. Budde.
Academic Press, San Diego, CA, Vol. 1: Vol. 4: 1983.

Absolute    Radiometry:    Electrically        Calibrated   Thermal Detectors   of Optical Radiation,
F. Hengstberger, editor. Academic Press, San Diego, CA,          1989.


C. L. Wyatt, Radiometric Calibration:            Theory and Methods, Academic Press, San Diego, CA,
1978.


C. L. Wyatt, Electro-Optical System Design: For Information Processing, McGraw-Hill, New
York, NY, 1991. Expanded and revised version of the author's Radiometric System Design.

W. R. McCluney, Introduction to Radiometry and Photometry, Artech House, Norwood, MA,
1994.


R. W. Boyd, Radiometry and the Detection of Radiation, Wiley, New York, NY, 1983.


R. H. Kingston, Optical Sources, Detectors,            and Systems:   Fundamentals and Applications,
Academic Press, San Diego, CA, 1995.

R. H. Kingston, Detection of Optical and Infrared Radiation, Springer- Verlag, New York, NY,
1978.




                                                      B-2


                                                                                                  .




New Developments and Applications in Optical Radiometry III, Metrologia 28 (3) 1991
New Developments and Applications in Optical Radiometry IV, Metrologia 30 (4) 1993.
New Developments and Applications in Optical Radiometry V, Metrologia 32 (6) 1996.
New Developments and Applications in Optical Radiometry VI, Metrologia 35 (4) 1998.
New Developments and Applications in Optical Radiometry VII, Metrologia 37 (5) 2000.
New Developments and Applications in Optical Radiometry VIII, Metrologia 40 (1) 2003.
New Developments and Applications in Optical Radiometry IX, Metrologia 43 (2) 2006.

Statistics/Error Analysis/Uncertainties


P. R.   Bevington, Data Reduction and Error Analysis for the Physical Sciences, McGraw-Hill,
New York, NY, 1969.

J. R. Taylor, An Introduction to Error Analysis:    The Study of Uncertainties               in       Physical
Measurements, University Science Books, Mill Valley, CA, 1982.

ANSI/NCSL Z540-2-1997, American National Standard for Expressing Uncertainty-U.S. Guide                          •




to the Expression of Uncertainty of Measurement.           Available for sale on-line through the NCSL
International website, http :// www.ncsli org/
                                          .      .




National Conference of Standard Laboratories (NCSL) Secretariat, 1800 30th Street, Suite 305B,
Boulder, CO 80301.


B. N. Taylor and C. E. Kuyatt, Guidelines for Evaluating and Expressing the Uncertainty of
NIST Measurement Results, Natl. Inst. Stand. Technol. (US), Tech. Note 1297 (1994 ed.). Also
available on-line, hit p://phvsics.nist.gov/T)ocumenl/tnl297.pdf         .




W. Mendenhall and T. Sincich, Statistics for Engineering and the Sciences, 3rd edition, Dellen
Publishing Company, San Francisco, CA, 1992.


NBS Handbook 91, Experimental Statistics, Natl. Bur. Stand. (U.S.), NBS HDBK 91, 1963.

Precision Measurement and Calibration, Harry Ku, editor, Natl. Bur. Stand. (U.S.), Spec. Publ.
300, Vol. 1, 1969.


Qualitv and Laboratory Accreditation


ANSI/ISO/IEC      17025:2005,    General      Requirements        for   the   Competence of Testing and
Calibration Laboratories.    Available for sale on-line through the NCSL International website,
http:/7www.ncsli.org/   .




NIST Handbook 150, National Voluntary Laboratory Accreditation Program Procedures and
General Requirements, C. D. Faison, J. Horlick, W. R. Merkel, V. R. White, Editors, 2006.
Available on-line at http:/7ts.nist.gov/Standards/214.cfm     .




                                                     B-3









```
