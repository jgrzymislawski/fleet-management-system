import { useEffect } from "react";
import { Link } from "react-router-dom";
import Navbar from "../navbar/Navbar";
import Footer from "../footer/Footer";
import { legalDocuments } from "./legalDocuments";
import "./LegalPage.css";

export default function LegalPage({ documentKey }) {
  const { title, content } = legalDocuments[documentKey];

  useEffect(() => {
    const previousTitle = document.title;
    document.title = title;
    window.scrollTo(0, 0);
    return () => { document.title = previousTitle; };
  }, [title]);

  return (
    <div className="legal-page">
      <Navbar />
      <main className="legal-content">
        <Link className="legal-back" to="/">← Strona główna</Link>
        <article className="legal-document">
          <h1>{title}</h1>
          {content}
        </article>
      </main>
      <Footer />
    </div>
  );
}
