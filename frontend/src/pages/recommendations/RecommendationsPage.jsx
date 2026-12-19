import { RecommendationResults } from './RecommendationResults.jsx'
import { OutcomeRecorder } from './OutcomeRecorder.jsx'

export function RecommendationsPage(props) {
  return (
    <>
      <RecommendationResults {...props} />
      <OutcomeRecorder {...props} />
    </>
  )
}
