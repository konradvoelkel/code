import {FontAwesomeIcon} from "../Symbol";
import {faUser} from "../symbole";
import StyledFirebaseAuth from "react-firebaseui/StyledFirebaseAuth";
// EiDL: `from "firebase"` zog das *ganze* SDK in das Bundle -- Firestore, Functions, Storage,
// Performance, App-Check und die Realtime Database, die diese Seite nie anfasst. Gebraucht wird
// hier nur `firebase.auth` (EmailAuthProvider und `firebase.auth()` unten), und genau so
// importiert es `book/store.js` auch. Gemessen am 15.11.2026: Firebase war mit 452 von 764
// Modulen und 56 % des Quelltexts die Mehrheit des ausgelieferten Bundles -- bei
// abgeschaltetem Firebase. So seit Stufe C des Abhängigkeitsabbaus.
import firebase from "firebase/app";
import "firebase/auth";
import {disableLogin, updateDatabase, updateUserData} from "../book/store";
import {FensterKnopf} from "../Fenster";
import terms from "../terms.json"

const HeaderLoginInfo = ({ email }) => {
  if (disableLogin) {
    return null;
  }
  return email ?
    <><FontAwesomeIcon icon={faUser}/> {email}</> :
    // Seit dem 22.11.2026 ein `<dialog>` (Fenster.jsx); ausgeliefert ist die Anmeldung nicht.
    <FensterKnopf
      knopf={(oeffnen) =>
        <button type="button" className="btn btn-primary" onClick={oeffnen}>
          <FontAwesomeIcon icon={faUser}/> {terms.login_or_sign_up}
        </button>}
      label={terms.login_or_sign_up}
  >
    {close =>
      <StyledFirebaseAuth
        uiConfig={{
          signInOptions: [
            {
              provider: firebase.auth.EmailAuthProvider.PROVIDER_ID,
              requireDisplayName: false,
            },
            // TODO not working because of cross origin isolation
            // firebase.auth.GoogleAuthProvider.PROVIDER_ID,
            // firebase.auth.FacebookAuthProvider.PROVIDER_ID,
            // firebase.auth.GithubAuthProvider.PROVIDER_ID,
          ],
          autoUpgradeAnonymousUsers: true,
          callbacks: {
            // Avoid redirects after sign-in.
            signInSuccessWithAuthResult: async (authResult) => {
              // Popup must be closed before updating user data to avoid memory leaks
              close();
              if (authResult.user) {
                await updateUserData(authResult.user);
              }
              return false;
            },

            // Ignore merge conflicts when upgrading anonymous users and continue signing in
            // The store will merge the user data
            signInFailure: async (error) => {
              if (error.code === 'firebaseui/anonymous-upgrade-merge-conflict') {
                // Note the upgrade in the old anonymous account
                await updateDatabase({upgradedFromAnonymous: true});

                await firebase.auth().signInWithCredential(error.credential);
                close();
              }
            }
          }
        }}
        firebaseAuth={firebase.auth()}
      />
    }
  </FensterKnopf>
}

export default HeaderLoginInfo;
