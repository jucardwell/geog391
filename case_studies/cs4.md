## Study Guide

### Format

- In class on Friday, April 16.
- Closed book and handwritten. You will not write any code.
- Nine questions, worth 20 points in total. Seven questions are worth 2 points and two are worth 3 points.
- The questions give you maps, plots and R output from datasets you have not seen before and ask you to interpret them.

### You Should Be Able To

1. Explain why one global regression can hide relationships that change across space (non-stationarity), and how GWR fits a separate regression at each location ([Beyond One Model](reading-beyond-one-model.qmd)).
2. Interpret a GWR bandwidth, a summary of local coefficients, a local coefficient map with significance, and an AICc and R-squared comparison with OLS.
3. Explain why variables are standardized before k-means clustering, and choose k from an elbow plot ([Beyond One Model](reading-beyond-one-model.qmd)).
4. Name clusters from a profile table and a map, and explain the cautions of geodemographic labels.
5. Explain what principal component analysis (PCA) does with overlapping variables, read a scree plot, use loadings to name a component, and interpret a map of PC1 scores as an index ([Beyond One Model](reading-beyond-one-model.qmd), [Geodemographic Clustering tutorial](clustering.qmd)).
6. Explain why spatial dependence makes interpolation possible, and explain how the power changes an IDW surface ([Continuous Surfaces reading](reading-continuous-surfaces.qmd), [Continuous Surfaces tutorial](continuous_surfaces.qmd)).
7. Interpret an empirical semivariogram and a fitted model: nugget, partial sill, sill and range.
8. Interpret a kriging prediction map and a kriging variance map, and explain what kriging gives that IDW cannot.
9. Explain leave-one-out cross-validation, use RMSE to compare surfaces, and explain how covariates can improve a surface.

### How to Read the Output

**GWR**

- A separate regression at each location, using nearby locations weighted by distance (the kernel, often bisquare).
- Bandwidth: how many neighbors (adaptive) or how far (fixed) each local regression reaches. Small bandwidths give local, changeable coefficients, and large ones give smooth surfaces. `bw.gwr()` chooses it by AICc.
- The coefficient summary (minimum, quartiles, maximum) shows how much each relationship varies. Compare it with the single OLS coefficient.
- Map the local coefficients and mark where they are significant. A coefficient that changes sign or is significant only in one region is non-stationary.
- AICc lower than OLS (by more than about 3) means letting relationships vary improves the model. R-squared will almost always rise, so rely on AICc.
- Local coefficients come from overlapping samples, so neighboring estimates are not independent, and many local tests are run at once.

**K-means clustering**

- Groups places so that places in the same cluster are as similar as possible on the chosen variables.
- Standardize variables as z-scores so variables with large ranges do not dominate the distances.
- Elbow plot: total within-cluster sum of squares for each k. Choose k where adding clusters stops reducing it by much. The elbow is often not sharp, so whether the clusters make sense matters too.
- Name clusters from their average profiles compared with the overall average, then map them.
- Results depend on the variables, k and the units (MAUP). Remember the ecological fallacy, and that labels are the analyst's choice and can stereotype places.

**Principal component analysis**

- PCA turns a set of standardized variables into new variables (principal components) that are weighted combinations of the originals. PC1 captures the most variation, and PC2 captures the most of what is left and is uncorrelated with PC1.
- Proportion of variance (`summary()` of a `prcomp()` result): the share of the total variation each component captures. A scree plot shows it for every component; look for where it flattens, as with an elbow plot.
- Loadings (`$rotation`): the weight of each variable in a component. Variables with large loadings, positive or negative, are what the component describes, so use them to name it. Loadings near 0 barely matter.
- Scores (`$x`): each place's value on a component. A map of PC1 scores is an index built from all of the variables at once.
- The sign of a component is arbitrary. Check the loadings before deciding what a high score means.
- Standardize first (`scale. = TRUE`) so a variable measured in dollars does not outweigh one measured in percents. As with clusters, the index depends on which variables go in and on the units (MAUP).

**IDW**

- IDW: each prediction is a weighted average of nearby values, with weights that fall with distance.
- Power: higher power gives nearby points much more weight (more local detail and spots around points). Lower power gives a smoother surface pulled toward the overall average.
- IDW is deterministic: it gives no measure of uncertainty, and it never predicts beyond the highest or lowest sample value.

**Semivariogram**

- Each point is the average semivariance for pairs of locations about that distance apart. Low semivariance means similar values.
- Nugget: semivariance at a distance of nearly 0 (measurement error or very small-scale variation).
- Partial sill: how much the curve rises above the nugget. Sill (nugget plus partial sill): where the curve levels off, about the total variance.
- Range: the distance where the curve levels off. Within it, closer locations are more alike; beyond it, locations are no longer spatially correlated.
- A curve that keeps rising and never levels off within the distances shown suggests a broad trend across the study area.
- `fit.variogram()` prints the nugget (Nug) and partial sill (Sph psill) and the range in map units, usually metres.

**Kriging**

- Uses the fitted semivariogram to set the weights, so the weights reflect the spatial structure of the data.
- Prediction map (`var1.pred`): the estimated value everywhere. Variance map (`var1.var`): how uncertain each prediction is. It is lowest at and near sample locations and highest far from them, and depends on where the samples are, not on their values.
- Universal or regression kriging adds covariates that explain part of the pattern.

**Cross-validation**

- Leave one location out, predict it from the rest, record the error, and repeat for every location.
- RMSE is the typical size of the prediction error in the variable's units. Lower is better.
- Compare RMSE with the differences that matter, such as how far values are from a standard.

### Practice Questions

1. Suppose a GWR of county median rent on percent with a bachelor's degree uses an adaptive bandwidth of 15 counties. Its AICc is 612 and the OLS AICc is 640. The local coefficient ranges from -0.9 to 6.1, and the OLS coefficient is 3.2. Interpret these results.
2. A local coefficient map shows a strong positive coefficient around the Triangle and Charlotte and a coefficient that is not significant in the northeast. Suggest one reason for the difference, and one caution in reading the map.
3. A k-means analysis uses median household income (in dollars) and percent renters without standardizing. Explain what goes wrong. Then explain how you would choose k from an elbow plot.
4. A cluster has the highest median income, the lowest percent renters and the longest commutes. Give it a name, and explain one risk of using that name in a public report.
5. Suppose a PCA of five standardized tract variables gives PC1 34% of the variance and PC2 22%. On PC1, percent renters (0.58), percent without a vehicle (0.52) and percent with a bachelor's degree (0.41) load strongly, and average household size loads -0.45. Name PC1, explain what a tract with a high PC1 score is like, and explain why you would check the loadings before reading a PC1 map.
6. You have nitrate concentrations from 40 monitoring wells in a rural agricultural region. Explain why Tobler's First Law makes it possible to estimate nitrate between the wells. Then compare an IDW surface with a power of 1 and one with a power of 4, and explain why they differ.
7. Suppose a fitted semivariogram for the nitrate data has a nugget of 0.8, a partial sill of 2.4 and a range of 6,000 metres. Interpret each value.
8. Explain why the kriging variance is highest at the edges of the region and lowest at the wells, and how a planner could use this map to add new wells.
9. Suppose leave-one-out cross-validation gives an RMSE of 1.9 mg/L for IDW (power 2) and 1.4 mg/L for ordinary kriging, and the safety limit is 10 mg/L. Explain what these numbers mean, which surface you would choose, and how fertilizer use near each location could improve the predictions.

### Answer Key {#practice-answers-4 ai="generated"}

Try the practice questions first, then check your answers.

<details class="practice-key">
<summary>Show the answers</summary>

1. The GWR fits better than OLS because its AICc is 28 lower. Each local model uses the 15 nearest counties. The relationship between education and rent changes across the state: in some places more graduates go with much higher rent (up to 6.1), and in others the relationship is weak or slightly negative (-0.9). The OLS coefficient of 3.2 is an average that hides this variation.
2. In the metro areas, degrees may lead to high-paying jobs and housing demand that push rents up, while in the northeast there are fewer of those jobs and rents vary for other reasons. One caution is that the local coefficients are estimated with overlapping neighbors and many tests, so some significant or not significant areas can be due to chance, and nearby coefficients are not independent.
3. K-means uses distance, and income is in tens of thousands of dollars while percent renters runs from 0 to 100, so income would decide the clusters almost on its own. Standardize first (z-scores). In an elbow plot, choose the k where adding another cluster stops lowering the within-cluster sum of squares by much, the bend in the curve.
4. A name such as "Commuter Suburbs" fits. One risk is that a name can stereotype a place and the people in it and hide the tracts that do not fit, and it may be used to make decisions about places that do not match the label.
5. PC1 could be called "Urban Renters": it is high where many people rent, many households have no vehicle, many adults have degrees and households are small. A tract with a high PC1 score is likely a dense area near a university or downtown. The loadings tell you what a high score means, and the sign of a component is arbitrary, so without them a dark area on the map could mean the opposite of what you assume.
6. Tobler's First Law says near things are more related than distant things, so wells close to a location tell us about its nitrate. With power 1, distant wells still have a lot of weight, so the surface is smooth and close to the average. With power 4, the nearest well dominates, so the surface has sharp spots around each well.
7. The nugget of 0.8 is the variance between wells at almost the same location, from measurement error or very small-scale variation. The partial sill of 2.4 is the extra variance from spatial structure, so the total sill is 3.2, the variance between wells that are far apart. The range of 6,000 m means wells more than about 6 km apart are not related.
8. Kriging variance depends on distance to the data. At a well the value is known, so the uncertainty is lowest, and at the edges there are few wells nearby, so it is highest. A planner could add new wells where the variance is highest to reduce uncertainty the most.
9. RMSE is the typical prediction error when each well is left out and predicted from the others: about 1.9 mg/L for IDW and 1.4 mg/L for kriging. I would choose kriging because its errors are smaller, which matters for deciding which places are near the 10 mg/L limit. Adding fertilizer use as a covariate (universal or regression kriging) could improve the predictions because nitrate depends on it.

</details>
